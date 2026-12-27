"""Rebuild the return intercept trial from the selected notebook."""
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
        subprocess.run(["git", "apply", HERE / "intercept.patch"], cwd=folder, check=True)
        return package(archive, kit, output, base=BENCH / "ring-stacking/brief",
                       updates={folder / "agent.py": "agent.py",
                                HERE / "test_return_intercept.py": "tests/test_return_intercept.py"})


if __name__ == "__main__":
    print(build(*(Path(p).resolve() for p in sys.argv[1:])))
