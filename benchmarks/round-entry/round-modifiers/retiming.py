"""Compare original and timed goals on the twelve retained candidate cameras."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


COMPARATOR = "a67242951a7a769874bd303b5ff0ae1935dfb65f91db7e3948529dbb39e4f9e1"
SOURCES = {
    "scoring-conditions": "b517c2f7205e19368ec53dd7a11083cd6c6e23508e8719fa7dbec139e6ad0bfb",
    "score-intent": "b5ab493d4e79a3deb5aac0bb447e02d74e2be316c339bc48bdcbd2845cf0a35d",
}


def compare_game(compare, step, rows, original):
    opening = {}

    def observe(player, record, controls):
        packet, _ = record
        action = step(player, record, controls)
        if packet["frame"] == 4:
            neutral = packet["info"]["description"] == original["description"]
            opening["neutral" if neutral else "timed"] = action
        return action

    result = compare(observe, rows, original)
    assert opening.keys() == {"timed", "neutral"}
    return dict(result, opening=opening)


def compare_set(cameras, compare, root, source):
    read = cameras.live.read
    outcome = read(root / "outcome.json", source)
    summary = read(root / "summary.json", outcome["summary"])
    lock = read(root / "freeze.json", outcome["freeze"])
    original = read(root.parent / "one-key/registration.json", lock["source"])
    assert summary["freeze"] == outcome["freeze"] and summary["players"] == lock["players"]
    assert lock["games"] == original["names"] == list(summary["games"])
    assert len(lock["games"]) == 6

    games = {}
    for name in lock["games"]:
        rows = cameras.rows(root, name, summary, lock["players"]["candidate"])
        registry = original["games"][name]["registry"]
        games[name] = compare_game(compare, cameras.opening.step, rows, registry)
    return dict(source=source, matched=sum(row["matched"] for row in games.values()),
                recorded=sum(row["recorded"] for row in games.values()), games=games)


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    comparator = rounds / "score-intent/retiming.py"
    assert sha256(comparator.read_bytes()).hexdigest() == COMPARATOR
    prior = run_path(str(comparator))
    helper = rounds / "visible-turns/replay.py"
    assert sha256(helper.read_bytes()).hexdigest() == prior["CAMERAS"]
    cameras = run_path(str(helper))["Cameras"](args)
    sets = {}
    for name, source in SOURCES.items():
        sets[name] = compare_set(cameras, prior["compare"], rounds / name, source)
    return dict(player=args.pin, matched=sum(group["matched"] for group in sets.values()), sets=sets)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(args), indent=2, allow_nan=False))
