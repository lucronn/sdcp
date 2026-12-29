"""Check both 20 Hz cameras and all delivered actions using the two published referees."""

import sys
from argparse import ArgumentParser
from functools import partial
from pathlib import Path
from runpy import run_path


def verify_pair(pairs, benchmarks, name, case, notebooks, turns):
    import compare as boards

    shooting = name == "word"
    referee = "clear-shots" if shooting else "board-buttons"
    verify = run_path(str(benchmarks / referee / "compare.py"))["verify"]
    cards = {}
    for role, notebook in notebooks.items():
        folder = pairs / f"{name}-{role}"
        if shooting:
            cards[role], _, _ = verify(folder, case, notebook, boards, turns)
        else:
            cards[role] = verify(folder, case, name, role, notebook, benchmarks, turns)

    parent, trial = cards["parent"], cards["trial"]
    boards.require(all(parent[k] == trial[k] for k in ("browser", "steps", "first", "seed")),
                   "Different opening conditions: " + name)
    if shooting:
        boards.require(parent["opening"] is None and trial["opening"] and trial["opening"]["verified"],
                       "Expected a new visible launch on the labeled shooting course")
        boards.require(trial["verified"] >= 12 and trial["forbidden"] == 0, "Shooting threshold missed")
        start = trial["opening"]["request"]
    else:
        outcome = trial["outcome"]
        moves = outcome["verified"] + len(outcome.get("hints", []))
        boards.require(trial["steps"] - trial["calls"]["skip"] == 1 + moves,
                       "Expected one start and only confirmed board moves: " + name)
        start = trial["start"]

    # The previous player waited. Check every JPEG through the first different reply.
    cameras = [boards.read(pairs / f"{name}-{role}" / "pictures.json") for role in ("parent", "trial")]
    for old, new in zip(*cameras, strict=True):
        boards.require(old["recent"] == new["recent"], "Different pictures before start: " + name)
        if new["frame"] == start:
            break
    return cards, start


def compare(lab, benchmarks):
    setup = run_path(str(Path(__file__).with_name("replay.py")))
    plan = setup["frozen"](lab, benchmarks)
    import compare as boards
    from kaggle_evaluation.core.relay import Client

    camera = run_path(str(benchmarks / boards.CAMERA))["camera_turns"]
    turns = partial(camera, serialize=partial(Client.serialize_request, None))
    games, prefixes = {}, {}
    for name, case in plan["cases"].items():
        pair, start = verify_pair(lab / "pairs", benchmarks, name, case, plan["notebooks"], turns)
        games[name] = pair
        prefixes[name] = start
        trial = pair["trial"]
        print(name, "start", start, "verified", trial.get("outcome", trial)["verified"], flush=True)
    totals = {key: sum(card[key] for pair in games.values() for card in pair.values())
              for key in ("steps", "pictures", "receipts", "input_timeouts")}
    boards.require(totals == {"steps": 1290, "pictures": 5160, "receipts": 1280, "input_timeouts": 0},
                   "Incomplete practice comparison")
    return {"freeze_sha256": setup["FREEZE"], "games": games, "matching_pictures": prefixes,
            "totals": totals, "passed": True}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("lab", "benchmarks", "kit", "output"):
        cli.add_argument(field, type=Path)
    args = cli.parse_args()
    if not __debug__ or not sys.flags.isolated or not sys.dont_write_bytecode:
        cli.error("Run Python -I -B with assertions enabled")
    sys.path.insert(0, str(args.kit.resolve()))
    result = compare(args.lab.resolve(), args.benchmarks.resolve())
    from play import save

    save(args.output, result)
