"""Verify the release and organizer kit, then apply the practice-only change."""

from hashlib import sha256
from pathlib import Path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "submission-output/public-roster/hosted-linux"))
from prepare import stage

if __name__ == "__main__":
    target = Path(sys.argv[1]).resolve()
    pins = json.loads((HERE / "inputs.json").read_text())
    stage(target, notebook_release=pins)
    subprocess.run(["git", "apply", str(HERE / "practice.patch")], cwd=target / "source", check=True)
    runner = (target / "source/practice_notebook.py").read_bytes()
    assert sha256(runner).hexdigest() == pins["runner"]
    subprocess.run([sys.executable, "build_submission.py", str(target / "after.ipynb")], cwd=target / "source", check=True)
    assert (target / "after.ipynb").read_bytes() == (target / "sdcp-contest.ipynb").read_bytes()
