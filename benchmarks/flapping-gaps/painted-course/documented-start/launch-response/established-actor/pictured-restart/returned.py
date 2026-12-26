"""Compare the practice starters from this private save and its selected parent."""
from pathlib import Path
from runpy import run_path
import sys
from native import HERE


if __name__ == "__main__":
    result = run_path(str(HERE.parents[1] / "returned.py"))["returned"](
        *map(Path, sys.argv[1:]), study=HERE, previous_study=HERE.parent)
    print({name: row["matching_pictures"] for name, row in result["games"].items()})
