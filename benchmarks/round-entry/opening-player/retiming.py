"""Replay the eighteen retained cameras under the timed and original objectives."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


def evaluate(args):
    rounds = args.benchmarks / "round-entry"
    history = rounds / "round-modifiers/retiming.py"
    assert sha256(history.read_bytes()).hexdigest() == "93371ae18297b57884f504d25baf2b1138d6bab9e7c21a6ade65c3445f54e6f7"
    replay = run_path(str(history))
    replay["SOURCES"]["round-modifiers"] = "e62230e40223cd1ef213ed4e5df3d97fd1f8b40eea153c115ed33f2c890914a0"
    return replay["evaluate"](args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve(), metavar=field.upper())
    cli.add_argument("pin", metavar="PIN")
    args = cli.parse_args()
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(args), indent=2, allow_nan=False))
