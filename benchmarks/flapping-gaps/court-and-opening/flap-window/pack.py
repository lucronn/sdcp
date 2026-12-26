"""Retain all matched cameras, the one-action intervention and the score-reading references."""
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent

if __name__ == "__main__":
    root, output = map(Path, sys.argv[1:])
    folders = {"dev-3", "independent-pilot", "one-action"}
    for case in json.loads((HERE / "cases.json").read_bytes()):
        folders.update(case["name"] + suffix for suffix in ("-before", "-after"))
    pack = run_path(str(HERE.parent / "pack_cameras.py"))["pack"]
    print(json.dumps(pack(root, output, folders)))
