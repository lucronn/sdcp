"""Reproduce the saved route player's native replays and two registered organizer pairs."""

import argparse
import sys
import tarfile
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
KEYBOARD = HERE.parents[1]
BENCH = KEYBOARD.parents[1]
SAVED = run_path(str(KEYBOARD / "prepared/kaggle/verify.py"))
read, save = SAVED["read"], SAVED["save"]
SCHEDULE = {"known": (4, 4, 982643, "gap", 90), "unseen": (4, 4, 418937, "tile", 90)}
ORIGINALS = ("development", "fresh-a", "fresh-b")


def records(games, case, role, evidence):
    folder = games / f"{case}-{role}/game"
    turns = SAVED["lines"](folder / "turns.jsonl")
    controls = {r["frame"]: [r["tool"], r["params"]] for r in turns}
    pictures = {
        round(t * 20): key
        for packet in read(folder / "pictures.json")
        for t, key in packet["recent"]
    }
    receipts = {
        r["frame"]: {k: v for k, v in r["previous"].items() if k != "wall_latency_s"}
        for r in turns[1:]
    }
    swaps = [
        (s["before"], s["after"], s["key"])
        for s in read(evidence / (role + "-swaps.json"))
    ]
    return turns, controls, pictures, receipts, swaps


def score(games, case, kit, source, identities, evidence):
    sys.path.insert(0, str(KEYBOARD))
    from experiment import measure

    result = measure(
        games, case, kit, source, evidence, cases=SCHEDULE, study=identities
    )
    lanes = [records(games, case, r, evidence) for r in ("selected", "trial")]
    players = {}
    for role, (turns, controls, pictures, receipts, swaps) in zip(
        ("selected", "trial"), lanes
    ):
        game = result["runs"][role]
        solved = (
            game["won_s"] is not None
            and game["consecutive_solved_readings"] >= 2
            and not game["changed_after_win"]
            and not game["unreadable_after_win"]
            and game["final"] == [*range(1, 16), 0]
        )
        players[role] = {
            "notebook": game["notebook"],
            "moves": len(swaps),
            "won_s": game["won_s"],
            "decisions": len(controls),
            "camera_frames": len(pictures),
            "observed_receipts": len(receipts),
            "clean_receipts": game["clean_observed_receipts"],
            "opening_frames": [t["frame"] for t in turns[:3]],
            "opening_ms": turns[0]["relay_ms"],
            "maximum_reply_ms": max(t["relay_ms"] for t in turns),
            "verified": (
                solved
                and game["clean_clock"]
                and len(swaps) == game["confirmed_swaps"]
                and not game["faults"]
                and not game["dropped"]
                and not game["refused"]
            ),
        }
    _, c1, p1, r1, s1 = lanes[0]
    _, c2, p2, r2, s2 = lanes[1]

    def matches(a, b):
        return sum(t in b and b[t] == value for t, value in a.items())

    compared = {
        "matching_controls": matches(c1, c2),
        "matching_camera_frames": matches(p1, p2),
        "matching_receipts": matches(r1, r2),
        "same_swap_sequence": s1 == s2,
    }
    same = compared == {
        "matching_controls": 449,
        "matching_camera_frames": 1796,
        "matching_receipts": 448,
        "same_swap_sequence": True,
    }
    valid = result["passed"] and all(p["verified"] for p in players.values())
    if case == "known":
        valid = valid and same and len(s1) == len(s2) == 63
    report = {
        "case": case,
        "shuffle": result["shuffle"],
        "same_opening": result["identical_opening"],
        "players": players,
        "comparison": compared,
        "passed": valid,
    }
    save(evidence / "score.json", report)
    return report


def pair(root, evidence, selected, returned, case, rescore):
    sys.path.insert(0, str(KEYBOARD))
    from experiment import export, play
    from native import stage_upstream

    left = selected
    if case == "unseen":
        left = root / "previous"
        prepare = run_path(
            str(BENCH / "submission-output/public-roster/hosted-linux/prepare.py")
        )
        prepare["stage"](left, notebook_release=read(HERE.parent / "release.json"))
    identities = root / "identities"
    identities.mkdir()
    digest = SAVED["digest"]
    save(identities / "release.json", {"notebook": digest(left / "sdcp-contest.ipynb")})
    save(
        identities / "builds.json",
        {"trial": {"notebook": digest(returned / "sdcp-contest.ipynb")}},
    )
    games = root / "games"
    asset = f"ubuntu-kaggle-{case}-route.tar.gz"
    if rescore:
        cache = root / "cache"
        cache.mkdir()
        pins = read(HERE / "evidence.json")
        archive = SAVED["require_asset"](cache, pins["release"], asset, pins["files"])
        with tarfile.open(archive) as original:
            original.extractall(games, filter="data")
    else:
        upstream = stage_upstream(root)
        (left / "installed").symlink_to(left / "source", target_is_directory=True)
        (returned / "installed").symlink_to(
            selected / "source", target_is_directory=True
        )
        for role, package in (
            ("trial", returned),
            ("selected", left),
            ("reference", left),
        ):
            play(
                games,
                upstream,
                selected / "kit",
                package,
                case,
                role,
                cases=SCHEDULE,
                study=identities,
            )
        export(games, case, evidence / asset)
    actual = score(
        games, case, selected / "kit", selected / "source", identities, evidence
    )
    if rescore and actual != read(HERE / (case + ".json")):
        raise ValueError(
            "The original cameras and receipts did not reproduce the published score"
        )
    print(case, actual["players"], actual["comparison"], flush=True)
    return actual["passed"]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=["replay", *SCHEDULE])
    cli.add_argument("work", type=Path)
    cli.add_argument("--rescore", action="store_true")
    args = cli.parse_args()
    if args.rescore and args.mode == "replay":
        cli.error("Use --rescore with one of the two archived organizer pairs.")
    root = args.work.resolve()
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    selected, returned, pins = SAVED["stage"](root, study=HERE)
    if args.mode == "replay":
        passed = SAVED["replay"](
            root, evidence, selected, returned, pins, study=HERE, cases=ORIGINALS
        )
    else:
        passed = pair(root, evidence, selected, returned, args.mode, args.rescore)
    if not passed:
        raise SystemExit(
            "First-attempt evidence differs from a registered check. See the scorecard."
        )
