"""Replay the six scoring-conditions cameras under both high-score descriptions."""
from argparse import ArgumentParser
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


CAMERAS = "5c5ffd5689e26ec63fb4d69e73e9e31de261c9a8d68784d5843c52de5bf1bc7a"
SOURCE = "b517c2f7205e19368ec53dd7a11083cd6c6e23508e8719fa7dbec139e6ad0bfb"


def digest(actions):
    data = json.dumps(actions, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return sha256(data.encode()).hexdigest()


def replay(step, rows, description=None):
    from agent import Agent

    player = Agent()
    actions = []
    for _, packet, tools in rows:
        # Each run gets the recorded receipt even after the players disagree.
        observation, catalog = deepcopy((packet, tools))
        info = observation["info"]
        if description is not None:
            info["description"] = description
        actions.append(step(player, (observation, catalog), info["controls"]))
    return actions


def compare(step, rows, original):
    assert len(rows) == 299
    for _, packet, _ in rows:
        assert packet["info"]["controls"] == original["controls"]
        assert packet["info"]["description"] != original["description"]

    neutral = replay(step, rows, original["description"])
    timed = replay(step, rows)
    matched = recorded = 0
    first_difference = first = None
    for (turn, packet, _), plain, clock in zip(rows, neutral, timed, strict=True):
        recorded += clock == turn["action"]
        if plain == clock:
            matched += 1
        elif first_difference is None:
            first_difference = packet["frame"]
            first = dict(neutral=plain, timed=clock)
    assert rows[2][1]["frame"] == 12
    return dict(neutral=digest(neutral), timed=digest(timed), matched=matched,
                first_difference=first_difference, recorded=recorded, first=first,
                frame12=dict(neutral=neutral[2], timed=timed[2]))


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == CAMERAS
    cameras = run_path(str(helper))["Cameras"](args)
    read = cameras.live.read
    root = rounds / "scoring-conditions"
    outcome = read(root / "outcome.json", SOURCE)
    summary = read(root / "summary.json", outcome["summary"])
    lock = read(root / "freeze.json", outcome["freeze"])
    original = read(rounds / "one-key/registration.json", lock["source"])
    assert summary["freeze"] == outcome["freeze"] and summary["players"] == lock["players"]
    assert lock["games"] == original["names"] == list(summary["games"])
    assert len(lock["games"]) == 6

    games = {}
    for name in lock["games"]:
        rows = cameras.rows(root, name, summary, lock["players"]["candidate"])
        games[name] = compare(cameras.opening.step, rows, original["games"][name]["registry"])
    return dict(player=args.pin, source=SOURCE, games=games,
                matched=sum(game["matched"] for game in games.values()),
                recorded=sum(game["recorded"] for game in games.values()))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(args), indent=2, allow_nan=False))
