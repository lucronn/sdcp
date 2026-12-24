"""Freeze the notebook and source for both hosts of one stock practice run."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "submission-output"))
from sync_notebook import selected_release

HISTORICAL = {
    "original": HERE / "inputs.json",
    "responsive-minefield": BENCH / "pictured-minefield/responsive-grid/stock-clock/inputs.json",
    "faster-first-maze-picture": BENCH / "first-person-maze/opening-bounds/stock-clock/inputs.json",
    "next-contact-racer": BENCH / "racing-health/next-program-clearance/stock-clock/inputs.json",
    "pictured-column-player": BENCH / "four-in-a-row/stable-install.json",
}


def resolve(choice):
    if choice == "selected":
        readme = (BENCH.parent / "README.md").read_text()
        manifest = selected_release(readme=readme, include_source=True)
    else:
        manifest = json.loads(HISTORICAL[choice].read_bytes())
    return {key: manifest[key] for key in ("release", "notebook", "source")}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("choice", choices=["selected", *HISTORICAL])
    print(json.dumps(resolve(parser.parse_args().choice), separators=(",", ":")))
