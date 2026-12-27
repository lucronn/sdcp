"""Compare the candidate's first four Mac games with the earlier saved Kaggle copy."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from build_player import HERE, SELECTED, read

sys.path.insert(0, str(SELECTED))
from check_starters import compare_starters, mac
from mac_stock import circuit


def compare(cache):
    previous = mac(cache, SELECTED, SELECTED / "mac-entry-archive.json")
    package = HERE / "package.json"
    identity = read(package)["notebook"]
    current = circuit(cache, HERE / "mac-stock-archive.json", package, identity)
    report = compare_starters(previous, current)
    games = report["comparison"]
    agreements = all(g["matching_pictures"] == g["matching_controls"] == 149 for g in games.values())
    return dict(selected=read(SELECTED / "hosted.json")["returned_sha256"], trial=identity,
                passed=agreements and report["passed"], comparison=report)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("cache", type=Path, help="Location of earlier downloaded archives")
    cli.add_argument("--check", action="store_true")
    if not __debug__:
        cli.error("Run with assertions enabled")
    args = cli.parse_args()
    report = compare(args.cache)
    if args.check:
        assert report == read(HERE / "starters.json")
        print("Reproduced four comparisons", report["passed"])
    else:
        print(json.dumps(report, indent=2, allow_nan=False))
