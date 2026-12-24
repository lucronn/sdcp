"""Check the wire request hashes and recorded participant receipts for each game."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from camera_replay import camera_turns


def verify(root, kit):
    sys.path.insert(0,str(kit))
    from kaggle_evaluation.core.relay import Client
    serialize = Client("localhost").serialize_request
    totals = {}
    for layout in ("standard","wide"):
        for role in ("parent","trial"):
            name = layout+"-"+role
            folder = root/name
            declared = json.loads((folder/"practice.json").read_bytes())["steps"]
            totals[name] = sum(1 for _ in camera_turns(folder,declared,serialize))
            assert totals[name] == declared
    return totals


if __name__ == "__main__":
    root, kit, dest = map(Path,sys.argv[1:])
    dest.write_text(json.dumps(verify(root,kit),indent=2)+"\n")
