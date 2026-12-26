"""Run the selected Fifteen notebook as returned by Kaggle against recorded and live organizer inputs."""

from argparse import ArgumentParser
from collections import Counter
import ctypes
from functools import partial
import json
from pathlib import Path
import platform
from runpy import run_path
import sys
import tarfile

HERE = Path(__file__).resolve().parent
PREPARED = HERE.parent
BENCH = PREPARED.parents[2]
KAGGLE = BENCH / "maze-reserves/visible-charge/last-point/reduced-camera/kaggle"
sys.path.insert(0, str(KAGGLE))
from replay_native import install_readers
from records import digest, require_asset, restore_notebook

CASES = ("gap-a", "gap-b", "tile", "fresh")
SCHEDULE = {"gap-a": (4, 4, 631784, "gap", 90)}


def read(path):
    return json.loads(path.read_bytes())


def lines(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def save(path, value):
    path.write_text(json.dumps(value, indent=2) + "\n")


def stage(root, *, study=HERE):
    package = read(study.parent / "package.json")
    entry = read(study.parent / "selected-entry.json")
    host = read(study / "hosted.json")
    bins = read(study / "readers.json")
    if not (
        host["release_notebook"] == entry["notebook"] == package["notebook"]
        and host["returned_sha256"] == bins["returned_notebook"]
        and host["version"] == bins["version"]
        and host["status"] == "COMPLETE"
        and entry["release"] == bins["release"]
        and sorted(bins["helpers"])
        == sorted(package["native_helpers"])
        == sorted(host["compiled_helpers_in_output"])
    ):
        raise ValueError("Saved version, release or helper identities differ")
    selected = root / "release"
    run_path(str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py"))["stage"](
        selected, notebook_release=entry
    )
    returned = root / "saved"
    returned.mkdir()
    book = returned / "sdcp-contest.ipynb"
    restore_notebook(selected / book.name, host, book)
    return selected, returned, bins


def loaded_helpers(source, expected):
    result = {}
    for line in Path("/proc/self/maps").read_text().splitlines():
        fields = line.split(maxsplit=5)
        if len(fields) < 6 or "x" not in fields[1]:
            continue
        path = Path(fields[5])
        if path.name in expected:
            if path != source / path.name:
                raise ValueError(f"Another installation supplied {path.name}")
            result[path.name] = digest(path)
            if result[path.name] != expected[path.name]["sha256"]:
                raise ValueError(f"Library differs from the Kaggle download: {path.name}")
    return result


def replay(root, evidence, selected, returned, bins, *, study=HERE, cases=CASES):
    if (platform.system(), platform.machine()) != ("Linux", "x86_64"):
        raise RuntimeError("Use native Linux x86-64 for the Kaggle binaries")
    cache = root / "cache"
    cache.mkdir()
    assets = read(study.parent / "archives.json")["files"]
    (archive_name,) = bins["asset"]
    archive = require_asset(cache, bins["release"], archive_name, bins["asset"])
    source = returned / "installed"
    modules = install_readers(
        returned / "sdcp-contest.ipynb", selected / "source", archive, source, bins["helpers"]
    )
    sys.path[:0] = [str(selected / "kit"), str(source)]
    from kaggle_evaluation.gga import gga_inference_server as server
    from kaggle_evaluation.core.relay import Client
    from kaggle_evaluation.gga_gateway import _parse_action

    camera_turns = run_path(str(BENCH / "unfamiliar-paddle/camera_replay.py"))["camera_turns"]
    before = loaded_helpers(source, bins["helpers"])
    results = {}
    for case in cases:
        archive = require_asset(cache, bins["release"], f"ubuntu-{case}.tar.gz", assets)
        folder = root / case
        with tarfile.open(archive) as tar:
            tar.extractall(folder, filter="data")
        game = folder / f"{case}-trial/game"
        if (
            read(game / "notebook/listening.json")["notebook_sha256"]
            != read(study / "hosted.json")["release_notebook"]
        ):
            raise ValueError("The original organizer loaded another release")
        server._agent = server._load_agent(source)
        after_start = loaded_helpers(source, bins["helpers"])
        rows, tools_used = [], Counter()
        for turn, context, obs, tools, _ in camera_turns(
            game, 449, partial(Client.serialize_request, None)
        ):
            reply = server.predict({"observation": obs, "tools": tools})
            action = list(_parse_action(reply))
            expected = [turn["tool"], turn["params"]]
            if (reply.get("meta") or {}).get("error"):
                raise ValueError(f"Saved participant errored at {case} frame {turn['frame']}")
            rows.append(
                {
                    "frame": turn["frame"],
                    "wire": context["wire_sha256"],
                    "picture": turn["image_sha256"],
                    "returned": action,
                    "expected": expected,
                }
            )
            tools_used[action[0]] += 1
        save(evidence / f"{case}-calls.json", rows)
        matches = sum(row["returned"] == row["expected"] for row in rows)
        exact_clock = [row["frame"] for row in rows] == list(range(4, 1800, 4))
        results[case] = {
            "verified_requests": len(rows),
            "matching_actions": matches,
            "first_frames": [r["frame"] for r in rows[:3]],
            "tools": dict(tools_used),
            "after_agent_start": after_start,
            "after_game": loaded_helpers(source, bins["helpers"]),
            "exact_clock": exact_clock,
        }
    for name, receipt in bins["helpers"].items():
        if digest(source / name) != receipt["sha256"]:
            raise ValueError(f"The installed contents of {name} changed")
        ctypes.CDLL(str(source / name))
    report = {
        "returned_notebook": digest(returned / "sdcp-contest.ipynb"),
        "system": platform.platform(),
        "module_count": len(modules),
        "before_agent_start": before,
        "loadable": sorted(bins["helpers"]),
        "games": results,
        "passed": all(r["exact_clock"] and r["matching_actions"] == 449 for r in results.values()),
    }
    save(evidence / "replay.json", report)
    return report["passed"]


def live(root, evidence, selected, returned, *, recording=None):
    sys.path.insert(0, str(PREPARED.parent))
    from experiment import export, measure, play
    from native import stage_upstream

    src = selected / "source"
    study = root / "identities"
    study.mkdir()
    for role, package in (("selected", selected), ("trial", returned)):
        pin = {"notebook": digest(package / "sdcp-contest.ipynb")}
        save(
            study / ("release.json" if role == "selected" else "builds.json"),
            pin if role == "selected" else {"trial": pin},
        )
    case = "gap-a"
    games = root / "games"
    kit = selected / "kit"
    if recording is None:
        upstream = stage_upstream(root)
        (selected / "installed").symlink_to(src, target_is_directory=True)
        (returned / "installed").symlink_to(src, target_is_directory=True)
        for role, package in (("trial", returned), ("selected", selected), ("reference", selected)):
            play(games, upstream, kit, package, case, role, cases=SCHEDULE, study=study)
        recording = evidence / "ubuntu-kaggle-v1-fifteen.tar.gz"
        export(games, case, recording)
    else:
        if digest(recording) != read(HERE / "live.json")["game_archive"]:
            raise ValueError("This recording differs from the published pair")
        with tarfile.open(recording) as archive:
            archive.extractall(games, filter="data")
    result = measure(games, case, kit, src, evidence, cases=SCHEDULE, study=study)
    records, cameras, swaps = {}, {}, {}
    for role in ("selected", "trial"):
        here = games / f"{case}-{role}/game"
        records[role] = lines(here / "turns.jsonl")
        cameras[role] = [
            (round(t * 20), h) for view in read(here / "pictures.json") for t, h in view["recent"]
        ]
        swaps[role] = [
            (s["before"], s["after"], s["key"]) for s in read(evidence / (role + "-swaps.json"))
        ]

    def same_rows(a, b, fields):
        return [{k: r[k] for k in fields} for r in a] == [{k: r[k] for k in fields} for r in b]

    old, new = records["selected"], records["trial"]

    # Wall latency is measured separately. Compare delivery and execution on the game clock.
    def deliveries(turns):
        return [
            (r["frame"], {key: value for key, value in r["previous"].items() if key != "wall_latency_s"})
            for r in turns[1:]
        ]

    old_receipts, new_receipts = deliveries(old), deliveries(new)
    previous_by_frame = dict(old_receipts)
    checks = {
        "opening_and_clock": all(
            [r["frame"] for r in lane] == list(range(4, 1800, 4)) for lane in (old, new)
        ),
        "both_solved": all(
            r["won_s"] is not None
            and r["final"] == [*range(1, 16), 0]
            and r["consecutive_solved_readings"] >= 2
            and not r["changed_after_win"]
            and not r["unreadable_after_win"]
            and not r["faults"]
            for r in result["runs"].values()
        ),
        "same_controls": same_rows(old, new, ("frame", "tool", "params")),
        "same_receipts": old_receipts == new_receipts,
        "same_pictures": cameras["selected"] == cameras["trial"] and len(cameras["trial"]) == 1796,
        "same_swaps": swaps["selected"] == swaps["trial"] and len(swaps["trial"]) == 97,
    }
    report = {
        "checks": checks,
        "passed": result["passed"] and all(checks.values()),
        "players": {},
        "game_archive": digest(recording),
        "matching_receipt_frames": sum(
            previous_by_frame.get(tick) == item for tick, item in new_receipts
        ),
    }
    for role in ("selected", "trial"):
        row = result["runs"][role]
        turns = records[role]
        report["players"][role] = {
            "first_frames": [t["frame"] for t in turns[:3]],
            "opening_ms": turns[0]["relay_ms"],
            "moves": row["confirmed_swaps"],
            "won_s": row["won_s"],
            "decisions": len(turns),
            "pictures": len(cameras[role]),
            "clean_receipts": row["clean_observed_receipts"],
        }
    save(evidence / "live.json", report)
    return report["passed"]


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("replay", "live", "rescore"))
    cli.add_argument("work", type=Path)
    args = cli.parse_args()
    root = args.work.resolve()
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    selected, returned, bins = stage(root)
    if args.mode == "rescore":
        cache = root / "cache"
        cache.mkdir()
        pins = read(HERE / "evidence.json")
        name = "ubuntu-kaggle-v1-fifteen.tar.gz"
        recording = require_asset(cache, bins["release"], name, pins)
        live(root, evidence, selected, returned, recording=recording)
        if read(evidence / "live.json") != read(HERE / "live.json"):
            raise SystemExit("The fresh-game scorecard did not reproduce")
        print("Reproduced the complete published live scorecard.")
        sys.exit(0)
    passed = (
        replay(root, evidence, selected, returned, bins)
        if args.mode == "replay"
        else live(root, evidence, selected, returned)
    )
    if not passed:
        raise SystemExit(
            "The saved comparison differs; see the original game records and individual checks"
        )
