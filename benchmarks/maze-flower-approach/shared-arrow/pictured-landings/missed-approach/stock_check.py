"""Compare the four stock games and verify both offline notebook save layouts."""

import sys
from argparse import ArgumentParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "qualification"
sys.path.insert(0, str(PREVIOUS))
from measure import compare_stock
from native import read, save

if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("previous", "trial", "notebook", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    pins = {role: HERE / name for role, name in read(HERE / "study.json")["pins"].items()}
    save(
        args.output,
        compare_stock(
            "ubuntu",
            args.previous,
            args.trial,
            args.notebook,
            pins=pins,
            previous_pin=read(PREVIOUS / "archives.json")["native-ubuntu-stock.tar.gz"],
            package=HERE / "package.json",
        ),
    )
