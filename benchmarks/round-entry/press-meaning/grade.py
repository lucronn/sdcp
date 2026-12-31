"""Grade one installed notebook on the two registered instruction files."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys


SHORT_PRESS = "67c974d28caa2f6bd4bc14948349a0c79a09be6d79af5f8a559781bffa7d3de8"
GRADER = "dca3c5125371c24fc56aeda7fb39b1e1c9b01fa547205411577ed583004614de"


def grader(benchmarks, lock):
    rounds = benchmarks / "round-entry"
    helper = rounds / "short-press/study.py"
    assert sha256(helper.read_bytes()).hexdigest() == SHORT_PRESS
    load = run_path(str(helper))["load"]
    blind = load(rounds / "round-clauses/blind.py", GRADER)
    blind.MIXED, blind.HEADS = lock["deck"], lock["heads"]
    return blind


def evaluate(args):
    lock = json.loads((args.root / "freeze.json").read_bytes())
    assert lock["scripts"]["grade.py"] == sha256(Path(__file__).read_bytes()).hexdigest()
    assert args.pin in lock["players"].values()
    return grader(args.benchmarks, lock).evaluate(args)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__, allow_abbrev=False)
    for field in ("benchmarks", "kit", "build"):
        cli.add_argument(field, type=lambda p: Path(p).resolve())
    cli.add_argument("pin")
    cli.add_argument("root", type=lambda p: Path(p).resolve())
    if not (__debug__ and sys.flags.isolated and sys.dont_write_bytecode):
        cli.error("Run python -I -B with assertions enabled")
    print(json.dumps(evaluate(cli.parse_args()), indent=2, allow_nan=False))
