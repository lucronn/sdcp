"""Check the confirmed-retry notebook against the paired split-word notebook cameras."""
from pathlib import Path
from runpy import run_path
import json
import sys

HERE=Path(__file__).resolve().parent
CASES=run_path(str(HERE/"native.py"))["CASES"]
sys.path.insert(0,str(HERE.parent))
from measure import measure


if __name__=="__main__":
    platform=sys.argv[1]
    root,kit,old_linux,old_mac,previous,candidate,reference=map(Path,sys.argv[2:])
    print(json.dumps(measure(platform,root,kit,old_linux,old_mac,previous,candidate,
                             study=HERE,cases=CASES,reference_folder=reference),indent=2))
