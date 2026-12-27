"""Build the three-block dig reader from the published purchase notebook."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from build import build


def build_near(archive, kit, output):
    return build(archive, kit, output, parent=HERE.parents[1] / "purchase", study=HERE, test="test_dig_rows.py")


if __name__ == "__main__":
    print(json.dumps(build_near(*map(Path, sys.argv[1:])), indent=2))
