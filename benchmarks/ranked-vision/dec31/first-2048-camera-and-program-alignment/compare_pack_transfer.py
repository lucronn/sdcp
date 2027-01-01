"""Collect the numbered CPU rehearsal and compare its scores and inputs with local play."""

import argparse
from datetime import datetime, timezone
import fcntl
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory
import time

from collect_hosted_judge import verify_settings
from compare_hosts import active_input_alignment, compare_photos, delivery_clocks, delivery_timing, match_frames, traces
from judge_schedule import digest, read
from prepare_pack_transfer import CASE, PROJECT, REGISTRATION, seal
from practice_pack_transfer import require


def collect(case):
    sys.path.insert(0, str(PROJECT / "experiments/kaggle_ranked_vision"))
    from kaggle_session import login, retry_expired_login

    build = read(case / "build.json")
    require(REGISTRATION, build["registration"])
    meta = read(case / "private/kernel-metadata.json")
    require(case / "private/kernel-metadata.json", build["metadata"])
    book = case / "private" / meta["code_file"]
    require(book, build["notebook_sha256"])
    request = read(case / "private-request.json")
    if ((request["kernel"], request["notebook_sha256"]) != (meta["id"], digest(book))
            or type(request["version"]) is not int or request["version"] < 1):
        raise ValueError("The numbered private request names a different package")
    tag = f"{request['kernel']}/{request['version']}"
    dest = case / "download"
    dest.mkdir(exist_ok=True)
    receipt = dest / "collection.json"
    if receipt.exists():
        done = read(receipt)
        if done["numbered"] != tag or done["build"] != digest(case / "build.json"):
            raise ValueError("The retained collection identifies a different private run")
        require(dest / "pack-evidence.tar.gz", done["archive"])
        require(dest / "panel/scores.json", done["scores"])
        return done
    api = login()
    previous = None
    while True:
        response = retry_expired_login(api, api.kernels_status, tag)
        status = response.status.name
        if status != previous:
            with (dest / "status.jsonl").open("a") as stream:
                print(json.dumps(dict(at=datetime.now(timezone.utc).isoformat(), numbered=tag, status=status,
                                      error=response.failure_message)), file=stream)
            print(tag, status, flush=True)
            previous = status
        if status not in {"NEW_SCRIPT", "INITIALIZING", "QUEUED", "RUNNING"}:
            break
        time.sleep(45)
    with TemporaryDirectory(dir=dest) as tmp:
        stage = Path(tmp)
        source = stage / "source"
        retry_expired_login(api, api.kernels_pull, tag, str(source), metadata=True, quiet=True)
        remote = read(source / "kernel-metadata.json")
        verify_settings(meta, remote)
        returned = source / Path(remote["code_file"]).name
        def cells(path):
            return [(c["cell_type"], "".join(c["source"])) for c in read(path)["cells"]]
        if cells(book) != cells(returned):
            raise ValueError("Kaggle returned different private rehearsal source cells")
        archive = dest / "pack-evidence.tar.gz"
        if not archive.is_file():
            outputs = stage / "outputs"
            page = None
            while True:
                _, page = retry_expired_login(api, api.kernels_output, tag, str(outputs), quiet=True, force=True,
                                              page_token=page, page_size=100, file_pattern=r"^pack-evidence\.tar\.gz$")
                if not page:
                    break
            for file in outputs.iterdir():
                if file.is_file():
                    file.replace(dest / file.name)
        if not (dest / "source").exists():
            source.rename(dest / "source")
        if status != "COMPLETE":
            raise RuntimeError(f"{tag} ended with {status}. See the retained log and archive under {dest}")
        if not (dest / "panel").exists():
            with tarfile.open(archive, "r:gz") as files:
                files.extractall(stage, filter="data")
            (stage / "panel").rename(dest / "panel")
    result = dict(numbered=tag, build=digest(case / "build.json"), source=digest(dest / "source" / returned.name),
                  archive=digest(archive), scores=digest(dest / "panel/scores.json"))
    seal(receipt, result)
    return result


def verified_panel(path, plan, *, registration=REGISTRATION):
    import polars as pl

    report = read(path / "scores.json")
    run = read(path / "run.json")
    if any(report.get(k) != v for k, v in run.items()) or run["registration"] != digest(registration):
        raise ValueError("The completed panel differs from its startup or registration")
    if read(path / "participant/listening.json")["notebook_sha256"] != report["notebook"] or report["notebook"] != plan["notebook_sha256"]:
        raise ValueError("The inference server did not start the registered notebook")
    require(path / "participant/agent.py", report["installed_agent"])
    details = read(path / "gga_run_details.json")["per_game_results"]
    with (path / "submission.parquet").open("rb") as parquet:
        submitted = pl.read_parquet(parquet).to_dicts()
    if (len(details) != len(plan["games"]) or len(submitted) != len(details)
            or {s["game_id"]: s["score"] for s in submitted} !=
            {r["game_id"]: r["normalized_score"] for r in details}
            or set(r["game_id"] for r in details) != set(plan["games"])):
        raise ValueError("The output rows do not cover the registered games")
    table = {}
    for r, game in zip(report["per_game"], details, strict=True):
        name = r["game"]
        if ((game["game_id"], game["status"], game.get("fixture_best"), game.get("score"), game["steps"], game.get("render_stats") or {}) !=
                (name, r["status"], r["raw"], r["normalized"], r["decisions"], r["render"])
                or game["seed"] != r["seed"] or r["seed"] != plan["seeds"][name]):
            raise ValueError(f"Score, clock or source differs for {name}")
        trace = traces(path, name)
        directory, turns, _ = trace
        if r["ledger_sha256"] is not None:
            require(directory / "turns.jsonl", r["ledger_sha256"])
        frames = [t["frame"] for t in turns]
        if len(frames) != game["steps"] or frames != sorted(set(frames)):
            raise ValueError(f"Incomplete or duplicated decisions on {name}")
        for turn in turns:
            if turn["fps"] != plan["clock_hz"] or turn["grid_frames"] != plan["grid_frames"]:
                raise ValueError(f"Unexpected decision grid on {name}")
            if turn["seconds"] <= 12:
                require(directory / "opening" / f"{turn['frame']:05d}.jpg", turn["image_sha256"])
        table[name] = r, trace
    return report, table


def readable_score(row, seconds):
    render = row["render"]
    return (row["status"] == "ok" and row["state"] not in (None, "unavailable")
            and not render.get("reader_lost") and not render.get("observer_failures")
            and render.get("game_s", 0) >= seconds - 0.2)


def compare(case, local):
    remote = case / "download/panel"
    witness = read(case / "download/collection.json")
    require(remote / "scores.json", witness["scores"])
    plan = read(REGISTRATION)
    a, left = verified_panel(local, plan)
    b, right = verified_panel(remote, plan)
    seconds = read(case / "build.json")["seconds"]
    if (a["installed_agent"] != b["installed_agent"] or a["game_seconds"] != b["game_seconds"]
            or seconds != a["game_seconds"]):
        raise ValueError("Hosts used different installed participants or game durations")
    local_name = {"macOS": "mac", "Darwin": "mac", "Linux": "linux"}.get(a["host"].split("-")[0], "local")
    games = []
    for name in plan["games"]:
        ar, at = left[name]
        br, bt = right[name]
        usable = readable_score(ar, seconds) and readable_score(br, seconds)
        raw = usable and ar["raw"] is not None and br["raw"] is not None
        norm = usable and ar["normalized"] is not None and br["normalized"] is not None
        decisions = [{r["frame"]: (r["tool"], r["params"]) for r in t[1]} for t in (at, bt)]
        comparison = dict(game=name, seed=ar["seed"], clock_complete_and_readable=usable,
                          raw_error=abs(ar["raw"]-br["raw"]) if raw else None,
                          normalized_error=abs(ar["normalized"]-br["normalized"]) if norm else None,
                          opening=compare_photos(at, bt), decisions=match_frames(*decisions),
                          effective_inputs=delivery_timing(at, bt))
        for host, row, trace in ((local_name, ar, at), ("kaggle", br, bt)):
            comparison[host] = dict(raw=row["raw"], normalized=row["normalized"], status=row["status"],
                                    state=row["state"], game_s=row["render"].get("game_s"),
                                    steps=row["decisions"], ack=len(trace[2]))
        games.append(comparison)
    result = dict(numbered=witness["numbered"], notebook=a["notebook"], registration=digest(REGISTRATION),
                  seconds=seconds, hosts=[a["host"], b["host"]], local_scores=digest(local / "scores.json"),
                  kaggle_scores=digest(remote / "scores.json"), games=games)
    for measure in ("raw_error", "normalized_error"):
        available = [g[measure] for g in games if g[measure] is not None]
        result[measure] = dict(measured=len(available), exact=sum(e == 0 for e in available))
        if measure == "normalized_error":
            result[measure]["mean_absolute"] = sum(available)/len(available) if available else None
    filename = "comparison.json" if local_name == "mac" else f"comparison-{local_name}.json"
    seal(case / filename, result)
    return result


def common_input_frames(mac, linux, kaggle):
    """Compare both local players with Kaggle on exactly the same witnessed grids."""
    clocks = {name: delivery_clocks(trace) for name, trace in (("mac", mac), ("linux", linux), ("kaggle", kaggle))}
    grids = clocks["mac"].keys() & clocks["linux"].keys() & clocks["kaggle"].keys()
    kaggle_acted = {grid for grid in grids if kaggle[2][grid][0] != "skip"}
    result = dict(shared_timed_acknowledgements=len(grids), kaggle_non_skip=len(kaggle_acted),
                  timed_on_each_host={host: len(rows) for host, rows in clocks.items()})
    for name, trace in (("mac", mac), ("linux", linux)):
        equal = {grid for grid in grids if trace[2][grid] == kaggle[2][grid]}
        local, remote = clocks[name], clocks["kaggle"]
        same_frame = {grid for grid in equal if local[grid].effect_frame == remote[grid].effect_frame}
        result[name] = dict(same_program=len(equal), same_program_and_effective_frame=len(same_frame),
                            same_non_skip_program_and_effective_frame=len(same_frame & kaggle_acted),
                            same_program_and_rendered_arrival_frame=sum(local[g].run_frame == remote[g].run_frame for g in equal),
                            same_program_and_counted_arrival_frame=sum(local[g].received_frame == remote[g].received_frame for g in equal),
                            acted_during_kaggle_skip=sum(trace[2][grid][0] != "skip" for grid in grids - kaggle_acted))
    return result


def freeze_forecasts(case, mac, linux):
    plan = read(REGISTRATION)
    build = read(case / "build.json")
    request = read(case / "private-request.json")
    numbered = f"{request['kernel']}/{request['version']}"
    if build["notebook_sha256"] != request["notebook_sha256"] or build["registration"] != digest(REGISTRATION):
        raise ValueError("The numbered save differs from the registered rehearsal")
    result = case / "host-forecasts.json"
    now = datetime.now(timezone.utc).isoformat()
    record = dict(sealed_utc=read(result)["sealed_utc"] if result.is_file() else now,
                  numbered=numbered, seconds=build["seconds"], registration=digest(REGISTRATION), predictions={})
    for name, path in (("mac", mac), ("linux", linux)):
        report, rows = verified_panel(path, plan)
        platforms = ("macOS-", "Darwin-") if name == "mac" else ("Linux-",)
        if not report["host"].startswith(platforms):
            raise ValueError(f"The {name} forecast received a panel from {report['host']}")
        if report["game_seconds"] != build["seconds"]:
            raise ValueError("Local game duration differs from the numbered rehearsal")
        record["predictions"][name] = dict(host=report["host"], report=digest(path / "scores.json"),
                                           games={g: {k: rows[g][0][k] for k in ("seed", "raw", "normalized", "state")}
                                                  for g in plan["games"]})
    seal(result, record)
    witness = case / "forecast-timing.json"
    if not witness.is_file():
        sys.path.insert(0, str(PROJECT / "experiments/kaggle_ranked_vision"))
        from kaggle_session import login, retry_expired_login

        api = login()
        status = retry_expired_login(api, api.kernels_status, numbered).status.name
        seal(witness, dict(checked_utc=datetime.now(timezone.utc).isoformat(), numbered=numbered,
                           forecast=digest(result), status=status,
                           prospective=status in {"NEW_SCRIPT", "INITIALIZING", "QUEUED", "RUNNING"}))
    timing = read(witness)
    if timing["forecast"] != digest(result) or timing["numbered"] != numbered:
        raise ValueError("The timing witness identifies a different result")
    return timing


def compare_local_hosts(case, mac, linux, *, align_active=False):
    plan = read(REGISTRATION)
    remote = case / "download/panel"
    request = read(case / "private-request.json")
    collection = read(case / "download/collection.json")
    build = read(case / "build.json")
    seconds = build["seconds"]
    if (collection["numbered"] != f"{request['kernel']}/{request['version']}"
            or request["notebook_sha256"] != build["notebook_sha256"]
            or collection["build"] != digest(case / "build.json") or build["registration"] != digest(REGISTRATION)):
        raise ValueError("The collection, numbered request or practice registration differs")
    require(remote / "scores.json", collection["scores"])
    folders = {"mac": mac, "linux": linux, "kaggle": remote}
    panels = {name: verified_panel(path, plan) for name, path in folders.items()}
    if (not panels["mac"][0]["host"].startswith(("macOS-", "Darwin-"))
            or not panels["linux"][0]["host"].startswith("Linux-")):
        raise ValueError("Expected a Mac panel and a Linux panel in that order")
    if (len({report["installed_agent"] for report, table in panels.values()}) != 1
            or any(report["game_seconds"] != seconds for report, table in panels.values())):
        raise ValueError("The three hosts did not play the same participant for the same duration")
    games = []
    for title in plan["games"]:
        rows = {name: table[title][0] for name, (report, table) in panels.items()}
        inputs = [panels[name][1][title][1] for name in ("mac", "linux", "kaggle")]
        scores = {name: {k: row[k] for k in ("raw", "normalized", "state")} for name, row in rows.items()}
        games.append(dict(game=title, seed=plan["seeds"][title], scores=scores,
                          clock_complete_and_readable=all(readable_score(r, seconds) for r in rows.values()),
                          inputs=common_input_frames(*inputs)))
        if align_active:
            games[-1]["active_input_alignment"] = {
                name: active_input_alignment(panels[name][1][title][1], inputs[2]) for name in ("mac", "linux")}
    aggregates = {}
    for name in ("mac", "linux"):
        measured = [g["scores"] for g in games if g["clock_complete_and_readable"]]
        summary = {}
        for score in ("raw", "normalized"):
            common = [s for s in measured if all(host[score] is not None for host in s.values())]
            summary[score] = dict(common_games=len(common), exact=sum(s[name][score] == s["kaggle"][score] for s in common))
            if score == "normalized":
                summary[score]["mean_absolute_error"] = (sum(abs(s[name][score] - s["kaggle"][score]) for s in common)
                                                         / len(common)) if common else None
                positive = [s for s in common if s["kaggle"][score] > 0]
                summary["positive_kaggle_normalized"] = dict(games=len(positive),
                                                             exact=sum(s[name][score] == s["kaggle"][score] for s in positive))
        summary["input_counts"] = {k: sum(g["inputs"][name][k] for g in games) for k in games[0]["inputs"][name]}
        if align_active:
            counts = [g["active_input_alignment"][name]["counts"] for g in games]
            summary["active_input_alignment"] = {k: sum(c[k] for c in counts) for k in counts[0]}
        aggregates[name] = summary
    result = dict(numbered=collection["numbered"], registration=digest(REGISTRATION), seconds=seconds,
                  notebook=plan["notebook_sha256"], reports={name: digest(path / "scores.json") for name, path in folders.items()},
                  hosts={name: {k: report[k] for k in ("host", "python", "packages")} for name, (report, table) in panels.items()},
                  shared_timed_acknowledgements=sum(g["inputs"]["shared_timed_acknowledgements"] for g in games),
                  kaggle_non_skip=sum(g["inputs"]["kaggle_non_skip"] for g in games), aggregates=aggregates, games=games)
    filename = "three-host-active-inputs.json" if align_active else "three-host-comparison.json"
    seal(case / filename, result)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("submit", "collect", "compare", "compare-hosts", "freeze-forecasts"))
    cli.add_argument("--seconds", type=int, required=True)
    cli.add_argument("--local", type=Path)
    cli.add_argument("--linux", type=Path, help="Second local panel for a three-host comparison")
    cli.add_argument("--align-active", action="store_true",
                     help="Also compare ordered non-skip programs on exact and adjacent applied grids")
    args = cli.parse_args()
    if args.align_active and args.action != "compare-hosts":
        cli.error("--align-active is supported with compare-hosts")
    case = CASE / f"hosted-{args.seconds}"
    if args.action == "submit":
        sys.path.insert(0, str(PROJECT / ".state/kaggle-ranked-0600-20261231"))
        from save_private import main
        main(case, cpu=True)
    elif args.action == "collect":
        with (case / "collect.lock").open("a") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            print(collect(case)["numbered"])
    elif args.action in ("compare-hosts", "freeze-forecasts"):
        if args.local is None or args.linux is None:
            cli.error(f"{args.action} requires --local MAC_PANEL and --linux LINUX_PANEL")
        if args.action == "compare-hosts":
            print(compare_local_hosts(case, args.local, args.linux, align_active=args.align_active)["aggregates"])
        else:
            with (case / "forecast.lock").open("a") as lock:
                fcntl.flock(lock, fcntl.LOCK_EX)
                print(freeze_forecasts(case, args.local, args.linux))
    elif args.local is not None:
        print(compare(case, args.local)["normalized_error"])
    else:
        cli.error("Specify the local panel directory with --local")
