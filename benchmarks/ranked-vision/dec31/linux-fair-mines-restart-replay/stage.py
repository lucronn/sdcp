"""Build matched Linux input replays for the two audited Fair Mines score discrepancies."""

from argparse import ArgumentParser
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPO = HERE.parents[2]
sys.path[:0] = [str(HERE.parent), str(REPO / "experiments/kaggle_ranked_vision")]
from judge_schedule import digest, read, save
from replay_gpu import acknowledged, player_file


GAME = "fair_mines"
ARCHIVE = "three-readers-gpu-evidence.tar.gz"
INDEX = "three-readers-gpu-run.json"


def capture(path, audit):
    if digest(path) != audit["archive_sha256"]:
        raise ValueError(f"The archive differs from its independent score audit: {path}")
    pair, = [p for p in audit["pairs"] if p["game"] == GAME]
    with tarfile.open(path) as pack:
        index = json.load(pack.extractfile(INDEX))
        if (not index["complete"] or index["registration"] != audit["registration"]
                or index["selected"][GAME] != pair["attempt"]):
            raise ValueError("The selected pair differs from the audit")
        arms = {}
        for name, grade in pair["arms"].items():
            base = f"episodes/{GAME}/attempt-{pair['attempt']}/{name}"

            def member(file):
                key = f"{base}/{file}"
                data = pack.extractfile(key).read()
                if sha256(data).hexdigest() != index["files"][key]:
                    raise ValueError(f"Member differs from the source inventory: {key}")
                return data

            case = json.loads(member("case.json"))
            turns = [json.loads(line) for line in member("turns.jsonl").splitlines()]
            scores = [json.loads(line) for line in member("readings.jsonl").splitlines()]
            if (case["participant"] != audit["sources"][name] or case["seed"] != pair["seed"]
                    or case["seconds"] != pair["seconds"] or case["game"] != GAME
                    or max(r["best_value"] for r in scores if r["best_value"] is not None) != grade["raw"]):
                raise ValueError("The captured input or score belongs to a different episode")
            inputs = acknowledged(turns)
            last = turns[-1]
            end = last["delivery"]
            if end.get("ok"):
                if (end["frame"] != case["seconds"] * 20 or end["tool"] != last["reply"]["tool"]
                        or end.get("error") or end.get("dropped") or end["frame"] in inputs):
                    raise ValueError("The last applied program lacks a valid terminal delivery")
                inputs[end["frame"]] = [last["reply"]["tool"], last["reply"]["params"]]
            elif end.get("error") != "episode is stopped":
                raise ValueError("Unexpected unacknowledged terminal reply")
            arms[name] = (case, turns, scores, inputs)
    return arms


def build(output, frozen, warm):
    settle = read(frozen / "settlement.json")
    forecast = read(frozen / "forecast.json")
    collection = read(warm / "download/collection.json")
    build_info = read(warm / "build.json")
    source = frozen / "payload"
    plan = read(source / "registration.json")
    gpu = read(warm / "hosted-audit.json")
    linux = read(frozen / "linux-audit.json")
    launcher = REPO / ".state/kaggle-local-judge-20261231/linux-r50-short/source/runner/practice_notebook.py"
    if (collection["status"] != "COMPLETE" or collection["numbered"] != gpu["numbered"]
            or collection["files"][ARCHIVE] != gpu["archive_sha256"] or forecast["archive"] != linux["archive_sha256"]
            or settle["kaggle_audit"] != digest(warm / "hosted-audit.json")
            or forecast["linux_audit"] != digest(frozen / "linux-audit.json")
            or settle["forecast"] != digest(frozen / "forecast.json")
            or plan["player_builds"] != linux["sources"] or linux["sources"] != gpu["sources"]
            or digest(source / "registration.json") != linux["registration"]):
        raise ValueError("The numbered source, calibrated pair or registered fixture differs")
    times = [
        ("gpu", gpu, warm / "download" / ARCHIVE),
        ("linux", linux, frozen / ARCHIVE),
    ]
    captures = {host: capture(path, audit) for host, audit, path in times}
    spec = plan["games"][GAME]["spec"]
    brief = (spec["description"], spec["controls"])
    grid = 112
    original = captures["gpu"]["joint"][3][grid]
    replacement = captures["linux"]["joint"][3][grid]
    if (original != ["click", {"x": 211, "y": 454}] or replacement[0] != "sequence"
            or not any(s["buttons"] == ["left"] and (s["x"], s["y"]) == (181, 26)
                       for s in replacement[1]["steps"])):
        raise ValueError("The first loss-screen intervention is missing from its issuing ledger")
    turns = captures["gpu"]["joint"][1]
    next_parent = next(t["delivery"]["frame"] for t in turns if t["frame"] >= grid
                       and t["reply"]["tool"] != "skip"
                       and t["reply"].get("meta", {}).get("puzzle_routing", {}).get("route") == "parent")
    group = ["gpu-joint", "gpu-joint-linux-restart", "linux-joint", "gpu-v5", "linux-v5"]
    with TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp) / "prepared"
        work.mkdir()
        shutil.copyfile(HERE / "play.py", work / "play.py")
        rows = {}
        for arm in group:
            host, player = arm.split("-")[:2]
            case, _, scores, recorded = captures[host][player]
            actions = dict(recorded)
            if arm == "gpu-joint-linux-restart":
                actions[grid] = replacement
            target = work / f"{arm}.ipynb"
            player_file({brief: actions}, target)
            rows[arm] = dict(source_host=host, source_player=player, case=case,
                             notebook=digest(target), source_score=max(r["best_value"] for r in scores),
                             inputs={i: a for i, a in actions.items() if a[0] != "skip"})
        bundle_files = {p.name: digest(p) for p in source.iterdir() if p.is_file()}
        for name, identity in bundle_files.items():
            if name != "registration.json" and build_info["files"].get(name) != identity:
                raise ValueError(f"Incorrect mounted source: {name}")
        plan_path = output / "registration.json"
        registration = dict(registered_utc=read(plan_path)["registered_utc"] if plan_path.exists()
                            else datetime.now(timezone.utc).isoformat(),
                            numbered=gpu["numbered"], local_archive=linux["archive_sha256"],
                            gpu_archive=gpu["archive_sha256"], schedule=group, hosts=rows,
                            intervention=dict(effect_frame=grid, original=original, replacement=replacement,
                                              next_hosted_parent_effect=next_parent),
                            primary="First return to playing and best score after the original loss, before the "
                                    "next non-neutral parent program on the hosted trace.",
                            secondary="Full-clock raw and capped scores, opening camera, and agreement of "
                                      "non-neutral inputs at their acknowledged effect grids.",
                            comparison="Retrospective intervention using previously hosted inputs. Each condition "
                                       "is one fresh 60-second Linux organizer episode on the original seed.",
                            bundle_files=bundle_files, runner=digest(launcher), script=digest(work / "play.py"))
        save(work / "registration.json", registration)
        if output.exists():
            if {f.name: digest(f) for f in work.iterdir()} != {f.name: digest(f) for f in output.iterdir()}:
                raise ValueError("The existing frozen replay differs from this reconstruction")
        else:
            work.rename(output)
    return registration


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    state = REPO / ".state"
    cli.add_argument("output", type=Path)
    cli.add_argument("--forecast", type=Path, default=state / "kaggle-local-judge-20261231/three-reader-forecast")
    cli.add_argument("--warm", type=Path, default=state / "kaggle-camera-policies-20261231/puzzle-and-tile-readers/warmed")
    args = cli.parse_args()
    args.output.parent.mkdir(parents=True, exist_ok=True)
    print(build(args.output, args.forecast, args.warm)["intervention"])
