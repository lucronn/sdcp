"""Run each pinned notebook on the same organizer game for two minutes."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
FAMILY = HERE.parent / "flash-format/independent-modes/printed-buttons"
sys.path.insert(0, str(FAMILY))
from run_games import game, hosted

CASES = json.loads((HERE / "cases.json").read_bytes())


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("case", choices=CASES)
    parser.add_argument("records", type=Path)
    parser.add_argument("--hosted", action="store_true")
    for name in ("kit", "cache", "previous", "trial"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    case, root, settings = args.case, args.records.resolve(), CASES[args.case]
    if args.hosted:
        hosted(case, root, settings=settings, minutes=2,
               pins={"previous": HERE / "parent.json", "trial": HERE / "candidate.json"})
    else:
        root.mkdir(parents=True, exist_ok=True)
        game(case, root, args.kit.resolve(), args.cache.resolve(),
             {"previous": args.previous.resolve(), "trial": args.trial.resolve()},
             settings=settings, minutes=2)
