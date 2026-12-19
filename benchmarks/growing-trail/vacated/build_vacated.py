"""Rebuild the installed notebook and apply the two measured trail changes in order."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from freeze import build


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "stage", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    identity = build(
        **vars(args),
        selected=protocol["active"],
        change=HERE.parent / "pockets/room-for-the-body.patch",
        additional_changes=(HERE / "respect-emptied-cell.patch",),
    )
    print(json.dumps(identity, indent=2))
