"""Verify the real four-game comparison and human-readable evidence from the public starters."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE=Path(__file__).resolve().parent


def check(folders):
    folder,=folders
    books=[json.loads((p/"package.json").read_bytes())["notebook"] for p in (HERE,HERE.parent/"ring-stacking/confirmed-moves")]
    verify=run_path(str(HERE.parent/"ring-stacking/starters.py"))["verify"]
    return verify(folder,books=books,date="2033-06-15",salt="shade-starters-v1")


if __name__=="__main__":
    print(json.dumps(check([Path(sys.argv[1])]),indent=2))
