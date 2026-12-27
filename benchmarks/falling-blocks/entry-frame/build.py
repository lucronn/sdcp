"""Rebuild the entry-frame and descent trial from the selected notebook."""
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def build(archive, kit, output):
    package = run_path(str(BENCH / "flapping-gaps/court-and-opening/flap-window/build.py"))["build"]
    with tempfile.TemporaryDirectory() as temp:
        folder = Path(temp)
        with tarfile.open(archive) as files:
            files.extract("falling_blocks.py", folder, filter="data")
        subprocess.run(["git", "apply", HERE / "entry.patch"], cwd=folder, check=True)
        subprocess.run(["git", "apply", HERE / "descent.patch"], cwd=folder, check=True)
        return package(archive, kit, output, base=BENCH / "maze-reserves/harvest-step",
                       updates={folder / "falling_blocks.py": "falling_blocks.py",
                                HERE / "test_entry_and_descent.py": "tests/test_entry_and_descent.py"})


if __name__ == "__main__":
    print(build(*(Path(p).resolve() for p in sys.argv[1:])))
