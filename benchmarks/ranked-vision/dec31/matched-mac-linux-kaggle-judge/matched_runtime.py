"""Play a numbered CPU rehearsal locally and measure fresh decisions against its Kaggle run."""

import argparse
import fcntl
from importlib.metadata import version
from io import BytesIO
import math
from pathlib import Path
import platform
from statistics import fmean
import subprocess
import sys

from compare_hosts import compare, load_panel
from judge_schedule import digest, read, save


def registered_sources(source):
    protocol = read(source / "linux-registration.json")
    for name, expected in protocol["files"].items():
        path = Path(name)
        if path.is_absolute() or ".." in path.parts or digest(source / path) != expected:
            raise ValueError(f"Staged rehearsal changed at {name}")
    if (protocol["participant_sha256"] != protocol["files"]["participant.ipynb"]
            or protocol["judge_sha256"] != protocol["files"]["local_judge.py"]):
        raise ValueError("The participant and judge must match their numbered rehearsal")
    return protocol


def environment():
    import polars as pl

    buffer = BytesIO()
    pl.DataFrame({"score": [1.0]}).write_parquet(buffer)
    buffer.seek(0)
    if pl.read_parquet(buffer).to_dicts() != [{"score": 1.0}]:
        raise RuntimeError("The local Parquet runtime could not reproduce a score")
    return dict(platform=platform.platform(), python=sys.version, **{
        name: version(name) for name in ("playwright", "pillow", "polars", "grpcio", "numpy")})


def check_capture(panel, protocol):
    report, audit = load_panel(panel)
    pins = {"judge_sha256": protocol["judge_sha256"], "notebook_sha256": protocol["participant_sha256"],
            "registration_sha256": protocol["files"]["judge-registration.json"],
            "practice_runner_sha256": protocol["files"]["runner/practice_notebook.py"],
            "requested_game_seconds": protocol["seconds"], "practice_date": protocol["practice_date"],
            "seed_salt": protocol["seed_salt"]}
    if (any(report.get(key) != pin for key, pin in pins.items())
            or audit["audit_source_sha256"] != protocol["files"]["audit_local.py"]
            or audit["camera_source_sha256"] != protocol["files"]["judge-camera-sources.json"]):
        raise ValueError(f"Source, schedule or audit differs from the numbered rehearsal in {panel}")
    return report, audit


def play(source, kit, gym, output):
    protocol = registered_sources(source)
    versions = environment()
    output.mkdir(parents=True, exist_ok=True)
    with (output / "play.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        attempts = sorted((p for p in output.glob("attempt-*") if p.name[8:].isdigit()),
                          key=lambda p: int(p.name[8:]))
        # A completed game run with an interrupted audit can be graded without playing again.
        attempt = next((p for p in reversed(attempts) if (p / "panel/judge.json").is_file()), None)
        runner = source / "runner/practice_notebook.py"
        if attempt is None:
            number = int(attempts[-1].name[8:]) + 1 if attempts else 1
            attempt = output / f"attempt-{number}"
            attempt.mkdir()
            save(attempt / "environment.json", versions)
            with (attempt / "play.log").open("wb") as log:
                subprocess.run([sys.executable, "-B", "-u", source / "local_judge.py", "--kit", kit, "--gym", gym,
                                "--runner", runner, "--notebook", source / "participant.ipynb", "--sha256",
                                protocol["participant_sha256"], "--seconds", str(protocol["seconds"]),
                                "--output", attempt / "panel"], check=True, stdout=log, stderr=subprocess.STDOUT)
        panel = attempt / "panel"
        with (attempt / "audit.log").open("ab") as log:
            subprocess.run([sys.executable, "-B", source / "audit_local.py", panel, kit, runner, panel / "audit.json"],
                           check=True, stdout=log, stderr=subprocess.STDOUT)
        _, audit = check_capture(panel, protocol)
        result = dict(kernel=protocol["kernel"], panel=str(panel), audited_games=audit["games"],
                      registration_sha256=digest(source / "linux-registration.json"),
                      local_environment=read(attempt / "environment.json"), kaggle_environment=protocol["kaggle_environment"],
                      report_sha256=audit["report_sha256"], audit_sha256=digest(panel / "audit.json"))
        save(output / "completed.json", result)
        return result


def score_agreement(rows, cash_reading):
    games = []
    for row in rows:
        name = row["game"]
        label = cash_reading if name == "asteroid_capitalist" else "observed"
        local, kaggle = (row[host]["readings"][label] for host in ("first", "second"))
        raw = [value["value"] for value in (local, kaggle)]
        norm = [value["normalized"] for value in (local, kaggle)]
        bounded = any(value["lower_bound"] for value in (local, kaggle))
        delta = norm[0] - norm[1] if all(x is not None for x in norm) else None
        games.append(dict(game=name, raw=raw, normalized=norm, normalized_delta=delta, lower_bound=bounded,
                          paired_raw=all(x is not None for x in raw) and not bounded,
                          menu_without_a_raw_value=all(value.get("state") == "menu" and value["value"] is None
                                                       for value in (local, kaggle))))
    checked = [g for g in games if g["normalized_delta"] is not None and not g["lower_bound"]]
    with_raw = [g for g in games if g["paired_raw"]]
    return dict(games=games, normalized_readable_pairs=len(checked),
                normalized_agreements=sum(math.isclose(g["normalized_delta"], 0, abs_tol=1e-12) for g in checked),
                normalized_mean_absolute_difference=fmean(abs(g["normalized_delta"]) for g in checked) if checked else None,
                paired_raw_readings=len(with_raw), raw_agreements=sum(g["raw"][0] == g["raw"][1] for g in with_raw),
                shared_menus_without_raw_scores=sum(g["menu_without_a_raw_value"] for g in games))


def compare_runtimes(source, numbered, mac, linux):
    protocol = registered_sources(source)
    hosted = numbered / "hosted/panel"
    verification = read(numbered / "hosted/verification.json")
    request = read(numbered / "private-request.json")
    if (verification["kernel"] != protocol["kernel"] or verification["kernel"] != f"{request['kernel']}/{request['version']}"
            or verification["status"] != "COMPLETE" or verification["uploaded_notebook_sha256"] != protocol["uploaded_notebook"]
            or verification["report_sha256"] != protocol["reference_report_sha256"]
            or check_capture(hosted, protocol)[1]["report_sha256"] != verification["report_sha256"]):
        raise ValueError("The supplied Kaggle panel differs from its numbered CPU receipt")
    result = dict(kernel=protocol["kernel"], participant=protocol["participant_sha256"], seconds=protocol["seconds"],
                  kaggle_environment=verification["environment"], kaggle_report=verification["report_sha256"], hosts={})
    for name, panel, prefix in (("mac", mac, "macOS-"), ("linux", linux, "Linux-")):
        report, audit = check_capture(panel, protocol)
        if not report["platform"].startswith(prefix):
            raise ValueError(f"The supplied {name} capture has platform {report['platform']}")
        comparison = compare(panel, hosted, include_delivery_timing=True)
        rows = comparison["games"]
        timing = {key: sum(row["delivery_timing"][key] for row in rows) for key in rows[0]["delivery_timing"]}
        result["hosts"][name] = dict(platform=report["platform"], report_sha256=audit["report_sha256"],
                                     judge_sha256=report["judge_sha256"], timing=timing,
                                     local_missed_slots=sum(row["first"]["missed_slots"] for row in rows),
                                     kaggle_missed_slots=sum(row["second"]["missed_slots"] for row in rows),
                                     scores={label: score_agreement(rows, label) for label in (
                                         "highest_single_balance", "sum_across_lives")}, per_game=rows)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    for verb, paths in (("play", ("source", "kit", "gym", "output")),
                        ("compare", ("source", "numbered", "mac", "linux", "output"))):
        command = commands.add_parser(verb)
        for field in paths:
            command.add_argument(field, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    if args.command == "play":
        completed = play(args.source, args.kit, args.gym, args.output)
        print(completed["kernel"], completed["audited_games"], completed["panel"])
    else:
        summary = compare_runtimes(args.source, args.numbered, args.mac, args.linux)
        save(args.output, summary)
        print(summary["kernel"], args.output)
