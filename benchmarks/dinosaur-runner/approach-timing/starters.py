"""Read the trial's live four-game starter circuit against the downloaded Kaggle reference."""
import argparse
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def compare(root, reference):
    archive = root / "candidate-starters.tar.gz"
    if not archive.exists():
        run_path(str(BENCH / "mixed-practice-roster/evidence.py"))["archive"](root / "stock/records", archive)
    verify = run_path(str(BENCH / "numbered-tiles/keyboard-shortcuts/confirmed-route/stock.py"))["compare"]
    return verify(reference, archive, study=HERE)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("reference", type=Path)
    a = p.parse_args()
    print(json.dumps(compare(a.root, a.reference), indent=2))
