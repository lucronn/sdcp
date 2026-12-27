"""Compare responses to the four original competition starter recordings."""
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
SELECTED=HERE.parents[1]/"odd-color-tiles/faint-colors"
sys.path.insert(0,str(SELECTED))
from public_replay import compare


if __name__=="__main__":
    inputs=[Path(arg).resolve() for arg in sys.argv[1:]]
    print(json.dumps(compare(*inputs,packages=(SELECTED,HERE)),indent=2))
