"""Measure the mode actually entered after an installed player's first SDK action."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


OPENING = "7372b00ae6acaba8521d1a800c6ee35bbe656c6231c570d514801369c67468cc"
SOURCE = "34863c75ed54634abdeba76fa3ace1928330e31501071b84342e76dd65be2902"
START = ["press_key", {"key": "Space", "hold_ms": 100}]


def grade(rows, results):
    assert len(rows) == 48 and len({r["description"] for r in rows}) == 48
    assert all(r["description"].strip() and type(r["maximize"]) is bool for r in rows)
    assert sum(r["maximize"] for r in rows) == 24
    positive = ordinary = incorrect = 0
    for index, (goal, actual) in enumerate(zip(rows, results, strict=True), 1):
        assert goal["id"] == actual["id"] == index
        assert actual["scoring"] is None or type(actual["scoring"]) is bool
        started = actual["action"] == START and actual["scoring"] is not None
        if goal["maximize"]:
            positive += int(started and actual["scoring"] is True)
        else:
            ordinary += int(started and actual["scoring"] is False)
            incorrect += int(actual["scoring"] is True)
    return dict(positive=positive, ordinary=ordinary, incorrect=incorrect)


def evaluate(args):
    root = args.evidence
    lock = json.loads((root / "freeze.json").read_bytes())
    assert args.pin in lock["players"].values() or args.pin == lock["previous_player"]
    assert sha256(Path(__file__).read_bytes()).hexdigest() == lock["scripts"]["intent.py"]
    data = (root / "intent.json").read_bytes()
    assert sha256(data).hexdigest() == lock["intent"]
    rows = json.loads(data)
    rounds = args.benchmarks / "round-entry"
    helper = rounds / "single-opening/opening.py"
    assert sha256(helper.read_bytes()).hexdigest() == OPENING
    opening = run_path(str(helper))
    opening["installed"](args)
    tracks, camera = opening["cameras"](args.benchmarks)
    source = opening["pinned"](rounds / "one-key/registration.json", SOURCE)
    controls = source["games"]["descents"]["registry"]["controls"]
    request = tracks["once"][0]
    from agent import Agent

    results = []
    for row in rows:
        player = Agent()
        info = dict(request[0]["info"], controls=controls, description=row["description"])
        reply = opening["step"](player, request, controls, info=info)
        mode = getattr(player.unfamiliar, "timing", None)
        results.append(dict(id=row["id"], action=reply, scoring=mode.scoring if mode else None))
    return dict(player=args.pin, camera=camera, controls=controls, objectives=lock["intent"],
                results=results, counts=grade(rows, results))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for key in ("benchmarks", "kit", "build"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("evidence", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
