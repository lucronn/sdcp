"""Compare the preceding reader on exactly the same fresh instructions after registration."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def transfer(args):
    rounds = args.benchmarks / "round-entry"
    source = rounds / "round-clauses/blind.py"
    assert sha256(source.read_bytes()).hexdigest() == "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de"
    grader = run_path(str(source))
    previous = grader["pinned"](rounds / "short-press/outcome.json",
                                 "3eb42da1f753d0ced1c3eb88d005861abe891093e5b561f805f75c3e4b1b8e46")
    lock = grader["pinned"](args.root / "freeze.json", "c974db38bace4593dc28e7e327b136f379e98adb4c189672de2c7949ba91f149")
    args.pin = previous["players"]["candidate"]
    assert args.pin not in lock["players"].values()
    evaluate = grader["evaluate"]
    evaluate.__globals__.update(HEADS=lock["heads"], MIXED=lock["deck"])
    old = evaluate(args)
    current = json.loads((args.root / "held-candidate.json").read_bytes())
    assert current["notebook"] == lock["players"]["candidate"]
    for key in ("heads", "deck", "reference", "camera"):
        assert current[key] == old[key]

    gains, losses = [], []
    for before, after in zip(old["results"], current["results"], strict=True):
        for key in ("suite", "id", "expected"):
            assert before[key] == after[key]
        if before["matched"] != after["matched"]:
            changes = gains if after["matched"] else losses
            changes.append(dict(suite=after["suite"], id=after["id"], expected=after["expected"]))
    return dict(previous=old, candidate=current["notebook"], gains=gains, losses=losses)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for field in ("benchmarks", "kit", "build", "root"):
        parser.add_argument(field, type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        parser.error("Run python -I -B with assertions enabled")
    print(json.dumps(transfer(parser.parse_args()), indent=2, allow_nan=False))
