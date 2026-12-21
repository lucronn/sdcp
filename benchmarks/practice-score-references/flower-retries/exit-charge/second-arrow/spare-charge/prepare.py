"""Rebuild the reserve trial from the published crossing release and two-arrow patch."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def prepare(archive, source, notebook, shortage=False):
    variant = HERE / "supply-shortage" if shortage else HERE
    ids = json.loads((variant / "identity.json").read_bytes())
    with TemporaryDirectory() as tmp:
        previous = Path(tmp) / "previous.ipynb"
        subprocess.run(
            [
                sys.executable,
                str(HERE.parent / "prepare.py"),
                str(archive),
                str(source),
                str(previous),
            ],
            check=True,
        )
        assert sha256(previous.read_bytes()).hexdigest() == ids["parent"]
    agent = source / "agent.py"
    assert sha256(agent.read_bytes()).hexdigest() == ids["parent_agent"]
    subprocess.run(
        ["patch", "-p1", "-i", str(variant / "player.patch")], cwd=source, check=True
    )
    assert sha256(agent.read_bytes()).hexdigest() == ids["trial_agent"]
    test = "test_maze_entry_shortage.py" if shortage else "test_maze_surplus.py"
    shutil.copyfile(variant / test, source / "tests" / test)
    subprocess.run(
        [sys.executable, "build_submission.py", str(notebook)], cwd=source, check=True
    )
    assert sha256(notebook.read_bytes()).hexdigest() == ids["trial"]
    print(ids["trial"])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("archive", "source", "notebook"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--shortage", action="store_true")
    args = parser.parse_args()
    prepare(
        args.archive.resolve(),
        args.source.resolve(),
        args.notebook.resolve(),
        args.shortage,
    )
