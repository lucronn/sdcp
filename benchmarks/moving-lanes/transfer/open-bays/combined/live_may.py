"""Verify the first live May game of the combined notebook."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from games import score, changes, final_landing


def measure(game, notebook):
    pin = json.loads((HERE / "builds.json").read_bytes())["trial"]["notebook"]
    assert sha256(notebook.read_bytes()).hexdigest() == pin
    run = json.loads((game / "practice.json").read_bytes())
    assert run["practice_date"] == "2027-05-17" and run["practice_seed_salt"] == "may-bridge-relay"
    occupied = changes(game)
    return {"route": score(game, pin), "occupied": occupied, "final_landing": final_landing(game, occupied)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("--check", type=Path)
    args = cli.parse_args()
    result = measure(args.originals / "combined-live-may", args.originals / "notebooks/fast-steering-1.ipynb")
    if args.check:
        assert result == json.loads(args.check.read_bytes())
        print("The exact notebook and original game reproduce the scorecard.")
    else:
        print(json.dumps(result, indent=2))
