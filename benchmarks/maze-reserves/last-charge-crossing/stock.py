"""Compare the four standard games on the same host and check both Ubuntu save layouts."""

from argparse import ArgumentParser
from pathlib import Path
import sys

from memory import HERE

BENCH = HERE.parents[1]
sys.path.insert(
    0, str(BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification")
)
from measure import compare_stock
from native import read, save


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("selected_archive", "trial_archive", "trial_notebook", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--host", choices=("ubuntu", "mac"), default="ubuntu")
    args = cli.parse_args()
    previous = BENCH / "numbered-tiles/line-clicks/qualification"
    pins = {
        role: HERE / path for role, path in read(HERE / "study.json")["pins"].items()
    }
    result = compare_stock(
        args.host,
        args.selected_archive,
        args.trial_archive,
        args.trial_notebook,
        pins=pins,
        previous_pin=read(previous / "archives.json")[args.host + "-stock.tar.gz"],
        package=HERE / "package.json",
    )
    save(args.output, result)
