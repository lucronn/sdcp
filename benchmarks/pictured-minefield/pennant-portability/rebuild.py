"""Rebuild the exact candidate from the released source and check the changed reader."""

import json
from hashlib import sha256
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def rebuild(dest):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    package = HERE.parent / "visible-help/practice-source.tar.gz"
    assert digest(package) == pins["parent_source"]
    assert digest(HERE / "minefield.py") == pins["minefield"]
    with tarfile.open(package) as archive:
        archive.extractall(dest, filter="data")
    for name, expected in (("parent.ipynb", "release"), ("candidate.ipynb", "trial")):
        if expected == "trial":
            shutil.copy2(HERE / "minefield.py", dest / "minefield.py")
            shutil.copy2(HERE / "test_minefield_pennant.py", dest / "tests/test_minefield_pennant.py")
            shutil.copy2(HERE.parent / "pennant/test_minefield_finish.py", dest / "tests/test_minefield_finish.py")
        subprocess.run([sys.executable, "build_submission.py", name], cwd=dest, check=True)
        assert digest(dest / name) == pins[expected]
    assert (dest / "candidate.ipynb").read_bytes() == (HERE / "trial.ipynb").read_bytes()
    subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests", "-p", "test_minefield*.py"], cwd=dest, check=True)


if __name__ == "__main__":
    with TemporaryDirectory() as temp:
        rebuild(Path(temp))
