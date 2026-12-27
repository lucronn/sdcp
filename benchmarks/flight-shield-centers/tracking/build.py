"""Rebuild the fractional flight reader from the selected notebook."""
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
            files.extract("agent.py", folder, filter="data")
        subprocess.run(["git", "apply", HERE / "motion.patch"], cwd=folder, check=True)
        return package(archive, kit, output, base=BENCH / "maze-reserves/harvest-step",
                       updates={folder / "agent.py": "agent.py",
                                HERE / "test_cockpit_motion.py": "tests/test_cockpit_motion.py"})


if __name__ == "__main__":
    print(build(*(Path(p).resolve() for p in sys.argv[1:])))
