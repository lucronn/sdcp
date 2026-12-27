"""Run fresh pairs using the previous practice download and the combined notebook."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import sys

from build import HERE, PREVIOUS, build

sys.path.insert(0, str(PREVIOUS))
from record import SDK, play_pair, read


CASES = read(HERE / "cases.json")
PINS = {"previous": read(PREVIOUS / "package.json"), "trial": read(HERE / "package.json")}


def prepare(root):
    base = root / "selected"
    stage = run_path(str(SDK.with_name("prepare.py")))["stage"]
    stage(base, notebook_release=dict(PINS["previous"], release="requested-ring-count"), keep_source_archive=True)
    package = build(base / "practice-source.tar.gz", base / "kit", root / "build")
    if package != PINS["trial"]:
        raise ValueError("Unexpected combined participant")
    return base / "kit", base / "source", base / "sdcp-contest.ipynb", root / "build/sdcp-contest.ipynb"


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("cases", nargs="+", choices=CASES)
    cli.add_argument("--local", type=Path, nargs=4, metavar=("KIT", "READER", "PREVIOUS", "TRIAL"))
    args = cli.parse_args()
    root = args.root.resolve()
    kit, reader, previous, trial = [p.resolve() for p in args.local] if args.local else prepare(root)
    for case in args.cases:
        play_pair(root, case, kit, reader, {"previous": previous, "trial": trial}, CASES[case], PINS)
