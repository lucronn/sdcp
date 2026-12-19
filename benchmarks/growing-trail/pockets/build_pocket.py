"""Freeze the pocket trial against the previously frozen long-game notebook."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from freeze import build


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "stage", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    parent = json.loads((HERE / "protocol.json").read_bytes())["parent"]
    print(
        json.dumps(
            build(
                **vars(args), selected=parent, change=HERE / "room-for-the-body.patch"
            ),
            indent=2,
        )
    )
