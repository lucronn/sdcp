"""Replay the new notebook on the preceding experiment up to its first changed command."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "nearby-exit"
sys.path.insert(0, str(OLD))
from earlier import first_change


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("installed", type=Path)
    cli.add_argument("kit", type=Path)
    cli.add_argument("case", choices=["nov13", "nov18", "nov25", "nov26"])
    cli.add_argument("cache", type=Path)
    args = cli.parse_args()
    args.cache.mkdir(parents=True, exist_ok=True)
    result = first_change(args.installed, args.kit, args.case, "trial", args.cache, study=HERE, previous=OLD)
    print(json.dumps(result, indent=2))
