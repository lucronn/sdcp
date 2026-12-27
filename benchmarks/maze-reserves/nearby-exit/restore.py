"""Fetch the verified cameras, replay both notebooks, and reconcile the recorded score."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "repeated-walk"))
from score import QUAL, score
from restore_pair import restore_pair
from check import read, review


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("label", choices=read(HERE / "archives.json")["pairs"])
    parser.add_argument("assets", type=Path)
    parser.add_argument("work", type=Path)
    parser.add_argument("--packages", type=Path, help="Use an existing pair of staged packages")
    args = parser.parse_args()
    host, case = args.label.split("-")
    assets = args.assets.resolve()
    row = restore_pair(host, case, assets, args.work.resolve(), args.packages, study_dir=HERE,
                       qualification=QUAL, scorer=score)
    files = read(HERE / "archives.json")["pairs"][args.label]
    live = review(assets / files["practice-records.tar.gz"], row, case, read(HERE / "study.json"))
    assert live == read(HERE / "results.json")["boards"][args.label]
    print(args.label, live["passed"], live["peak_full"])
