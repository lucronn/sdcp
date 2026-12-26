"""Restore and verify the separate short starter circuit."""

from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path

from run import HERE, read


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("host", choices=("mac", "ubuntu"))
    parser.add_argument("cache", type=Path)
    args = parser.parse_args()
    compare = run_path(str(HERE.parent / "finish-line" / "starters.py"))["compare_starters"]
    report = compare(args.host, args.cache / read(HERE / "archives.json")["release"], trial_study=HERE)
    if report != read(HERE / (args.host + "-starters.json")):
        raise ValueError("The starter circuit differs from the published scorecard")
    print(args.host, report["other_three_match"], report["save_layouts"])
