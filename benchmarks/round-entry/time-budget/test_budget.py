"""Check score direction, conflicting instructions and paired openings on published requests."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"
OUTCOME = "250a110b65a4cd1bfe6af57db55428801dac576dd2290d0905a023bf3feb0130"
RESTRICTIONS = (
    "Click the mouse to start the game.",
    "Wait for the green flag before playing.",
    "Press Enter to begin.",
    "The other player makes the first move.",
    "Do not play again after a loss.",
    "The game starts automatically.",
)


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    prior = rounds / "round-clock"
    replay = rounds / "visible-turns/replay.py"
    assert sha256(replay.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(replay))["Cameras"](args)
    from agent import Agent, round_score_objective

    read = cameras.live.read
    result = read(prior / "outcome.json", OUTCOME)
    lock = read(prior / "freeze.json", result["freeze"])
    summary = read(prior / "summary.json", result["summary"])
    panel = read(prior / "held-candidate.json", result["held"]["candidate"])
    assert summary["freeze"] == result["freeze"] and summary["players"] == lock["players"]
    assert panel["player"] == summary["players"]["candidate"]
    positive = [row for row in panel["results"] if row["launch"]]
    forms = panel["forms"]
    assert len(positive) == 24 and len(forms) == len(RESTRICTIONS) == 6
    directions = [row["id"] for row in positive if not round_score_objective(row["description"].lower())]

    briefs = rounds / "scoring-conditions/briefs.py"
    assert sha256(briefs.read_bytes()).hexdigest() == lock["scripts"]["briefs.py"]
    inspect = run_path(str(briefs))["inspect"]
    tracks, camera = cameras.opening.cameras(args.benchmarks)
    assert camera == panel["camera"]
    step = cameras.opening.step
    conflicts = 0
    for index, row in enumerate(positive):
        for layout, form in enumerate(forms):
            restriction = RESTRICTIONS[(index + layout) % len(RESTRICTIONS)]
            goal = row["description"] + " " + restriction
            actual = inspect(step, tracks["once"][0], form["controls"], goal)
            assert actual == dict(action=["skip", {}], policy=None), (row["id"], layout, restriction, actual)
            conflicts += 1

    original = read(rounds / "one-key/registration.json", lock["source"])
    assert original["names"] == lock["games"] and len(lock["games"]) == 6
    failures = {}
    for game in lock["games"]:
        registry = original["games"][game]["registry"]
        _, packet, tools = cameras.rows(prior, game, summary, panel["player"])[0]
        info = packet["info"]
        assert packet["frame"] == 4 and info["controls"] == registry["controls"]
        assert info["description"] != registry["description"]
        replies = {}
        for label, description in (("original", registry["description"]), ("timed", info["description"])):
            changed = dict(info, description=description)
            replies[label] = step(Agent(), (packet, tools), info["controls"], info=changed)
        if any(cameras.opening.physical(reply) != 100 for reply in replies.values()):
            failures[game] = replies

    assert not directions and not failures, dict(wrong_direction=directions, missed_openings=failures)
    return dict(player=args.pin, directions=len(positive), conflicts=conflicts, openings=len(lock["games"]))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
