"""Rebuild the combined picture reader from the sampled-vote notebook."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from build import build


def purchase(archive, kit, output):
    return build(archive,kit,output,parent=HERE.parent,study=HERE,test="test_purchase_rows.py")


if __name__ == "__main__":
    print(json.dumps(purchase(*map(Path,sys.argv[1:])),indent=2))
