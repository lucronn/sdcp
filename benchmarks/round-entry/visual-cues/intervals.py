"""Run every eligible pair of delayed skips against each installed player's own trajectory."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


REPEAT = "a1e6517945fa2d8a00b6177bd591d056653538c5b144da0d65c330eafad8fe61"
PARENT = "5832329e62791ba174fd8cda276aa993cfbe95a12a02aeaffc1d26d364760810"


def reference(replay, source):
    """Keep the last valid observation, including the first new decision it prompts."""
    from agent import Agent

    player = Agent()
    track = {}
    for frame, (packet, tools, original) in source.items():
        actual = replay["play"](player, packet, tools)
        track[frame] = packet, tools, actual
        if actual != original:
            return track, dict(frame=frame, original=original, new=actual)
    return track, None


def main(args):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "late-skip"
    assert sha256((prior / "repeat.py").read_bytes()).hexdigest() == REPEAT
    tests = run_path(str(prior / "repeat.py"))
    assert sha256((prior / "skip_delay.py").read_bytes()).hexdigest() == tests["SINGLE"]
    single = run_path(str(prior / "skip_delay.py"))
    study = rounds / "still-questions"
    replay = run_path(str(study / "replay.py"))
    summary = replay["pinned"](study / "episodes/summary.json", tests["SUMMARY"])
    registration = replay["pinned"](study / "registration.json", summary["registration"])
    freeze = replay["pinned"](study / "freeze.json", registration["freeze"])
    original = replay["pinned"](study / "replay-candidate.json", tests["REPLAY"])
    replay["library"]["opening"]["installed"](args)
    cases, limits = [], {}
    for game, source in single["recorded_games"](args, replay, summary, freeze):
        # Freeze eligibility on the original actions. Later decisions cannot
        # extend the comparison beyond the first new undelayed action.
        track, change = reference(replay, source)
        limits[game] = dict(last=max(track), change=change)
        if change:
            assert game in ("count", "dmissile") and change["new"][0] == "press_key"
        for delays in tests["SCHEDULES"]:
            for interval in tests["eligible"](source, delays, single["delivery"]):
                assert interval["next_press"] <= max(track)
                result = tests["compare"](replay, single["delivery"], track, interval, delays)
                cases.append(dict(game=game, **result))
        print(game, len(cases), file=sys.stderr, flush=True)
    assert set(limits) == {name for name, g in original["games"].items()
                           if g["first_difference_from_recorded_frame"] is None}
    by_schedule = {}
    for delays in tests["SCHEDULES"]:
        chosen = [row for row in cases if row["delays_ms"] == delays]
        by_schedule["+".join(map(str, delays))] = tests["totals"](chosen)
    held = [row for row in cases if row["active_through_both"]]
    assert len(cases) == 317 and len(held) == 62
    totals = tests["totals"](cases)
    if args.pin == PARENT:
        assert all(not row["change"] for row in limits.values())
        assert (totals["next_press"], totals["complete"]) == (316, 314)
    return dict(notebook=args.pin, evaluator=REPEAT, limits=limits, totals=totals,
                held=tests["totals"](held), by_schedule=by_schedule, cases=cases)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda value: Path(value).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(main(cli.parse_args()), indent=2, allow_nan=False))
