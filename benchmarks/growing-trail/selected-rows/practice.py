"""Run and score the registered new food sequence with the existing organizer harness."""
from argparse import ArgumentParser
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"route-layers"))
from live import run, score

PINS = {"previous": HERE/"release.json", "candidate": HERE/"candidate.json"}
SALT = "selected-snake-rows-20261226"

if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    sub = p.add_subparsers(dest="mode", required=True)
    for name, fields in (("run", ("out","kit","previous","candidate","asset")), ("score", ("folder","output"))):
        cmd = sub.add_parser(name)
        for field in fields:
            cmd.add_argument(field, type=lambda s: Path(s).resolve())
    args = vars(p.parse_args())
    mode = args.pop("mode")
    (run if mode == "run" else score)(**args, pins=PINS, salt=SALT)
