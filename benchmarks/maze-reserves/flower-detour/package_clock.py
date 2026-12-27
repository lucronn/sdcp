"""Retain the single new game alongside the earlier pair of immutable controls."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1] / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path[:0] = [str(TEN), str(HERE.parent / "repeated-walk")]
from pack import pack
from archive import prepare


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("work", type=Path)
    cli.add_argument("host", choices=["mac", "ubuntu"])
    cli.add_argument("output", type=Path)
    cli.add_argument("--case", choices=("nov25", "nov26", "nov28", "dec06"), default="nov26")
    args = cli.parse_args()
    pair = args.work / "evidence/pair"
    pack(args.work / "games", args.work / "records", pair, cases=("trial",))
    prepare(pair, f"{args.host}-{args.case}", args.output)
