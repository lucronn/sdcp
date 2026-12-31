"""Rebuild the calibration measurements from the compact evidence."""

import argparse
from datetime import datetime
import json
import math
from pathlib import Path
from statistics import median
import tarfile
from tempfile import TemporaryDirectory

from compare_hosts import load_panel, traces
from judge_history import backtest, forecast
from judge_schedule import digest, read, save
from local_judge import aggregate
from replay_evidence import verify


HERE = Path(__file__).resolve().parent


def latencies(delays):
    if not delays:
        return dict(median_reply_ms=None, p95_reply_ms=None)
    return dict(median_reply_ms=median(delays),
                p95_reply_ms=sorted(delays)[math.ceil(0.95 * len(delays)) - 1])


def replay_set(path, benchmarks):
    summary = verify(path, benchmarks)
    with tarfile.open(path) as archive:
        with archive.extractfile("evidence/replay-agreement.json") as report_file:
            report = json.load(report_file)
        for game in report["games"]:
            for side, host in game["hosts"].items():
                with archive.extractfile(f"evidence/{side}/{game['game']}/turns.jsonl") as ledger:
                    host.update(latencies([json.loads(line)["relay_ms"] for line in ledger]))
    games = report["games"]
    return dict(summary, source_archive_sha256=report["archive_sha256"],
                replay_control_sha256=report["replay_control_sha256"],
                local_platform=report["local_platform"], started_utc=report["started_utc"],
                finished_utc=report["finished_utc"], game_seconds=report["duration_per_game_s"],
                non_neutral_acknowledged=sum(g["non_skip"] for g in games),
                non_neutral_matched=sum(g["matched_non_skip"] for g in games),
                exact_openings=sum(g["camera"]["opening_gpu"] == g["camera"]["opening_local"] for g in games),
                host_totals={side: {
                    key: (math.fsum if key == "game_wall_s" else sum)(g["hosts"][side][key] for g in games)
                    for key in ("missed_slots", "input_timeouts", "game_wall_s", "game_s")
                } for side in ("gpu", "local")}, per_game=games)


def pack_cpu(folder, path, audit_path):
    report = read(folder / "judge.json")
    audit = read(audit_path)
    if audit["report_sha256"] != digest(folder / "judge.json") or audit["games"] != len(report["per_game"]):
        raise ValueError("The CPU panel differs from the chosen audit")
    with tarfile.open(path, mode="x:gz") as bundle:
        bundle.add(audit_path, arcname="panel/audit.json")
        for name in ("judge.json", "run.json", "gga_run_details.json", "submission.parquet"):
            bundle.add(folder / name, arcname="panel/" + name)
        for row in report["per_game"]:
            directory, rows, _ = traces(folder, row["game"])
            evidence = [directory / "turns.jsonl"] if rows else []
            if rows:
                evidence.append(directory / "opening" / f"{rows[0]['frame']:05d}.jpg")
            sample = directory / "sample-measurement.json"
            if sample.is_file():
                evidence.append(sample)
                evidence.extend(photo for photo in sorted(directory.rglob("*.jpg"))
                                if "opening" not in photo.relative_to(directory).parts)
            for file in evidence:
                bundle.add(file, arcname="panel/" + file.relative_to(folder).as_posix())


def cpu_panel(folder):
    report, audit = load_panel(folder)
    if digest(folder / "submission.parquet") != audit["gateway_parquet_sha256"]:
        raise ValueError("The gateway rows differ from the audit")
    if any(aggregate(report["per_game"], k) != v for k, v in report["scenarios"].items()):
        raise ValueError("The CPU practice bounds differ from the saved scores")
    games = []
    for row in report["per_game"]:
        directory, turns, received = traces(folder, row["game"])
        if len(turns) != row["recorded_decisions"] or len(received) != row["confirmed_input_receipts"]:
            raise ValueError(f"{row['game']}: CPU decision or input count differs")
        if turns and digest(directory / "opening" / f"{turns[0]['frame']:05d}.jpg") != turns[0]["image_sha256"]:
            raise ValueError(f"{row['game']}: CPU opening photo differs")
        games.append(dict(
            **{k: row[k] for k in ("game", "seed", "status", "game_seconds", "missed_slots",
                                   "gateway_score", "refused", "dropped", "readings")},
            browser=row["render"].get("browser"), renderer=row["render"].get("gl_renderer"),
            game_wall_s=row["render"].get("episode_wall_s"), decisions=len(turns), acknowledged=len(received),
            non_neutral_acknowledged=sum(tool != "skip" for tool, _ in received.values()),
            opening_frames=sum(turn["seconds"] <= 12 for turn in turns),
            **latencies([turn["relay_ms"] for turn in turns])))
    if (sum(g["acknowledged"] for g in games) != audit["confirmed_input_receipts"]
            or sum(g["opening_frames"] for g in games) != audit["checked_opening_frames"]):
        raise ValueError("CPU evidence counts differ from the audit")
    fields = ("notebook_sha256", "platform", "python", "started_utc", "finished_utc",
              "requested_game_seconds", "registration_sha256", "practice_runner_sha256", "judge_sha256")
    return dict(**{k: report[k] for k in fields}, audit=audit, scenarios=report["scenarios"], per_game=games,
                totals={key: (math.fsum if key == "game_wall_s" else sum)(
                    game[key] for game in games if game[key] is not None) for key in (
                    "game_seconds", "game_wall_s", "missed_slots", "decisions", "acknowledged",
                    "non_neutral_acknowledged", "opening_frames")},
                games_with_raw_counter=sum(any(v["value"] is not None for v in game["readings"].values())
                                           for game in games))


def rebuild(benchmarks):
    pins = read(HERE / "source-pins.json")
    for file, expected in pins["public_replay_score_readers"]["files"].items():
        if digest(benchmarks / file) != expected:
            raise ValueError(f"Published score reader differs from its pin: {file}")
    replay = {name: replay_set(HERE / "replays" / f"{name}-comparison.tar.gz", benchmarks)
              for name in ("ranked-v2", "v4-original", "v4-repeat")}
    for name, report in replay.items():
        if report["evidence_sha256"] != pins["replays"][name]["compact_archive_sha256"]:
            raise ValueError(f"The compact replay differs from its pin: {name}")
    repeat = replay["v4-repeat"]
    registration = read(HERE / "v4-repeat-registration.json")
    if (registration["ranked_sha256"] != repeat["ranked_sha256"]
            or registration["archive_sha256"] != repeat["source_archive_sha256"]
            or registration["games"] != [game["game"] for game in repeat["per_game"]]
            or registration["seeds"] != {game["game"]: game["seed"] for game in repeat["per_game"]}
            or datetime.fromisoformat(registration["registered_utc"]) >= datetime.fromisoformat(repeat["started_utc"])):
        raise ValueError("The second-seed replay differs from its preregistration")
    total = {key: sum(batch[key] for batch in replay.values()) for key in (
        "games", "score_matches", "acknowledged", "matched", "non_neutral_acknowledged", "non_neutral_matched",
        "extra_non_skip", "common_frames", "exact_jpegs", "exact_openings", "sampled_frames",
        "gpu_only_frames", "local_only_frames")}
    local = HERE / "r50/local-panel.tar.gz"
    if digest(local) != pins["r50_local"]["compact_archive_sha256"]:
        raise ValueError("The compact R50 panel differs from its pin")
    with TemporaryDirectory() as tmp, tarfile.open(local) as bundle:
        bundle.extractall(tmp, filter="data")
        cpu = cpu_panel(Path(tmp) / "panel")
    prediction = read(HERE / "v4-prospective.json")
    history, panels = prediction["history"], prediction["panels"]
    if (backtest(history, panels) != prediction["chronological_backtest"]
            or forecast(prediction["family"], prediction["candidate_sha256"],
                        datetime.fromisoformat(prediction["created_utc"]),
                        history, panels) != prediction["prospective"]):
        raise ValueError("The saved forecast could not be rebuilt from dated evidence")
    return dict(replays=replay, replay_totals=total, r50_local=cpu,
                forecast=dict(source_sha256=digest(HERE / "v4-prospective.json"), **prediction))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)
    pack = commands.add_parser("pack-cpu")
    pack.add_argument("panel", type=Path)
    pack.add_argument("archive", type=Path)
    pack.add_argument("--audit", type=Path)
    check = commands.add_parser("measure")
    check.add_argument("--benchmarks", type=Path, default=HERE.parent)
    check.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if args.command == "pack-cpu":
        pack_cpu(args.panel, args.archive, args.audit or args.panel / "audit.json")
    else:
        save(args.output, rebuild(args.benchmarks))
