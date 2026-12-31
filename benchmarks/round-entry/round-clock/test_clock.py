"""Check the published time references and conflicting instructions on a recorded opening."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


BRIEFS = "26f17c87b65ea5565415e19570bc852d0c8abe4088db9937f03b6dcdffc264e9"
OBJECTIVES = "de6f18a37b1047baac8d8e26a28da205c4df368f5c96caa8b196964947b6dbcd"
BASELINE = "3d481bc60b7346b86893efe7fe0cc6cc2a48672b37d9093b6f3c8d084257c997"
MISSES = (10, 22, 28)


def conflicts(goals):
    score = "Get the highest score you can in 60 seconds. "
    return {
        "unbound": "Aim for a high score before the timer expires. If you lose, use them for another attempt.",
        "other object": score + "You have a few seconds left. You have two tokens. Use them for another attempt.",
        "other key": score + "If you lose with time left, use Enter for another attempt.",
        "negated": score + "Lose with a few seconds to spare? Do not use them for another attempt.",
        "opening key": goals[10] + " Press Enter to begin.",
        "first player": "I will make the opening move. " + goals[22],
        "wait": goals[28] + " Wait for the green flag before playing.",
        "automatic": "The game starts automatically. " + goals[10],
    }


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    evaluator = rounds / "scoring-conditions/briefs.py"
    assert sha256(evaluator.read_bytes()).hexdigest() == BRIEFS
    briefs = run_path(str(evaluator))
    source = rounds / "single-opening/opening.py"
    assert sha256(source.read_bytes()).hexdigest() == briefs["OPENING"]
    opening = run_path(str(source))
    opening["installed"](args)
    rows = opening["pinned"](rounds / "opening-player/objectives.json", OBJECTIVES)
    goals = {row["id"]: row["description"] for row in rows if row["id"] in MISSES and row["launch"]}
    assert tuple(goals) == MISSES
    blocked = conflicts(goals)
    tracks, camera = opening["cameras"](args.benchmarks)
    reference = opening["pinned"](rounds / "monochrome/words.json", briefs["REFERENCE"])
    assert camera == reference["camera"]
    packet, tools = request = tracks["once"][0]
    incomplete = (
        ("frame", tools, dict(frames=packet["frames"][1:])),
        ("tool", [tool for tool in tools if tool.name != "press_key"], {}),
        ("held", tools, dict(held=dict(packet["held"], keys=["Space"]))),
        ("busy", tools, dict(program_left_s=0.4)),
    )
    layouts = [
        (policy, opening["controls"](heading, legend))
        for policy, heading in briefs["HEADINGS"].items()
        for legend in briefs["LEGENDS"]
    ]
    assert len(layouts) == len(set(layouts)) == 6
    inspect, step = briefs["inspect"], opening["step"]
    idle = dict(action=["skip", {}], policy=None)
    missed = set()
    positive = negative = skipped = 0
    for index, (policy, controls) in enumerate(layouts):
        expected = dict(action=["press_key", dict(key="Space", hold_ms=100)], policy=policy)
        for number, goal in goals.items():
            actual = inspect(step, request, controls, goal)
            if actual == idle:
                missed.add(number)
            else:
                assert actual == expected, (index, number, actual)
                positive += 1
        for name, goal in blocked.items():
            actual = inspect(step, request, controls, goal)
            assert actual == idle, (index, name, actual)
            negative += 1
        for name, catalog, changes in incomplete:
            actual = inspect(step, (packet, catalog), controls, goals[10], **changes)
            assert actual["action"] == idle["action"], (index, name, actual)
            skipped += 1

    if args.pin == BASELINE:
        assert positive == 0 and missed == set(MISSES), (positive, missed)
    else:
        assert not missed, sorted(missed)
    return dict(player=args.pin, positive=positive, negative=negative, incomplete=skipped,
                missed=sorted(missed), layouts=len(layouts))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
