"""Score the two frozen instruction panels with the published six-form grader."""

import json
import re
import sys
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from runpy import run_path

GRADER = "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de"
REVISION_50 = "d03f38df19800d5701bbc5cd02c866a086d209c88eee1f52b75441532a774ca9"


def evaluate(args):
    freeze = json.loads((args.root / "freeze.json").read_bytes())
    script = sha256(Path(__file__).read_bytes()).hexdigest()
    assert script == freeze["scripts"]["held.py"], "Grader changed after freeze"
    players = freeze["players"]
    assert set(players) == {"parent", "candidate"} and players["parent"] == REVISION_50
    assert re.fullmatch(r"[0-9a-f]{64}", players["candidate"])
    assert players["candidate"] != REVISION_50
    assert args.pin in players.values(), "Notebook outside frozen pair"

    path = args.benchmarks / "round-entry/round-clauses/blind.py"
    assert sha256(path.read_bytes()).hexdigest() == GRADER, path
    grader = run_path(str(path))
    deck = grader["pinned"](args.root / "deck.json", freeze["deck"])
    heads = grader["pinned"](args.root / "heads.json", freeze["heads"])
    assert isinstance(deck, list) and len(deck) == 36
    assert isinstance(heads, list) and len(heads) == 12
    assert all(isinstance(text, str) and text.strip() for text in heads)
    assert len(set(heads)) == 12
    for row in deck:
        assert type(row["id"]) in (str, int) and str(row["id"]).strip()
        assert isinstance(row["text"], str) and row["text"].strip()
        assert type(row["launch"]) is bool and type(row["retry"]) is bool

    # run_path returns a copy. Set the two panel pins in the shared namespace
    # of evaluate and examples, retaining the original revision 50 reference.
    score = grader["evaluate"]
    score.__globals__.update(MIXED=freeze["deck"], HEADS=freeze["heads"])
    return score(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
