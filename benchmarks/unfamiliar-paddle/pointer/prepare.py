"""Create the paired practice registry from the original two external paddle games."""
import json
import shutil
from hashlib import sha256
from pathlib import Path
import sys

CONTROLS = "Move the mouse left and right to position the paddle along the bottom of the court."


def prepare(source, output):
    protocol = json.loads((Path(__file__).resolve().parents[1] / "protocol.json").read_bytes())
    for fixture in protocol["fixtures"].values():
        asset = source / "assets" / (fixture["source"] + ".html")
        assert sha256(asset.read_bytes()).hexdigest() == fixture["sha256"]
    shutil.copytree(source, output, ignore=shutil.ignore_patterns("__pycache__"))
    target = output / "games.json"
    registry = json.loads(target.read_bytes())
    registry["games"]["court_a"]["controls"] = CONTROLS
    target.write_text(json.dumps(registry, indent=2) + "\n")


if __name__ == "__main__":
    prepare(Path(sys.argv[1]), Path(sys.argv[2]))
