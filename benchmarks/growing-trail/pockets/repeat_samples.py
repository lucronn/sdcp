"""Rerun any lower Linux public sample under the registered trial-first protocol."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from repeat_practice import run_pairs


if __name__ == "__main__":
    project, work, previous = map(Path, sys.argv[1:])
    ids = json.loads((HERE / "identity.json").read_bytes())
    run_pairs(
        project,
        work,
        work / "linux-control",
        work / "linux-trial",
        previous,
        work / "pocket.ipynb",
        ids,
    )
