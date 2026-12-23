"""Rebuild the two-flower player and play its one registered practice pair."""
from argparse import ArgumentParser
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from trial import build, digest, play_games


def prepare(root):
    stage = root / "trial"
    source = stage / "source"
    build(root / "released", stage)
    identities = json.loads((HERE / "identity.json").read_bytes())
    if digest(stage / "sdcp-contest.ipynb") != identities["parent"]["notebook"]:
        raise ValueError("The starting deadline notebook differs from registration")
    subprocess.run(["git", "apply", "--no-index", "--unidiff-zero", HERE / "pair.patch"],
                   cwd=source, check=True)
    for file in (HERE.parent / "test_deadline.py", HERE / "test_flower_pair.py"):
        shutil.copyfile(file, source / "tests" / file.name)
    book = stage / "sdcp-contest.ipynb"
    subprocess.run([sys.executable, source / "build_submission.py", book], cwd=source, check=True)
    if {"notebook": digest(book), "agent": digest(source / "agent.py")} != identities["trial"]:
        raise ValueError("Rebuilt player differs from the registered candidate")
    native, = (cell for cell in json.loads(book.read_bytes())["cells"] if cell["id"] == "native-helpers")
    subprocess.run([sys.executable, "-c", "".join(native["source"]) + "\nassert all(results.values())"],
                   cwd=source, check=True)
    with (root / "candidate-tests.log").open("w") as log:
        subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=source,
                       env={**os.environ, "PYTHONPATH": str(stage / "kit")},
                       stdout=log, stderr=log, check=True)
    return stage


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    prepare(root)
    play_games(root, "october", "2027-10-19", ("released", "trial"), 2)
