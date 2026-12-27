"""Rebuild the early-offer notebook from the pinned practice release."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
SAMPLED = HERE.parent / "sampled-block-votes"
sys.path.insert(0, str(SAMPLED))
from build import build

if __name__ == "__main__":
    archive, kit, output = map(lambda value: Path(value).resolve(), sys.argv[1:])
    result = build(archive, kit, output, parent=SAMPLED / "dig-rows/nearby",
                   study=HERE, test="test_first_offer.py")
    print(json.dumps(result,indent=2))
