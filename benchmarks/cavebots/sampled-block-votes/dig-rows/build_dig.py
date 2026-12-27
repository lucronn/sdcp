"""Build the dig experiment from the published purchase notebook source."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from build import build


def build_dig(archive, kit, output):
    return build(archive, kit, output, parent=HERE.parent / "purchase", study=HERE, test="test_dig_rows.py")


if __name__ == "__main__":
    print(json.dumps(build_dig(*map(Path, sys.argv[1:])), indent=2))
