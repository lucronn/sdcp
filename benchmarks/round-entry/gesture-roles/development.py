"""Replay both prior independent instruction sets on the new notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def evaluate(args):
    args.root = args.benchmarks / "round-entry/press-meaning"
    path = args.root / "freeze.json"
    assert sha256(path.read_bytes()).hexdigest() == "d7f3176f3a28966dd3054e0326a0a5d7322dfdcd92fc37980d6a6e2f0946f1b7"
    lock = json.loads(path.read_bytes())
    grade = args.root / "grade.py"
    assert sha256(grade.read_bytes()).hexdigest() == lock["scripts"]["grade.py"]
    blind = run_path(str(grade))["grader"](args.benchmarks, lock)
    return blind.evaluate(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Use python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
