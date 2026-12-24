"""Build the one-line opening experiment from the exact selected source package."""
from hashlib import sha256
import json
from pathlib import Path
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BASE = "ef060c62635066339e1c9c3e063dcdf825d4abccce0dabacec1d06c698934848"
OLD = "    def __init__(self):\n        self.dungeon = DungeonNavigator()"
NEW = "    def __init__(self):\n        Image.preinit()\n        self.dungeon = DungeonNavigator()"


def build(released, target):
    source = released / "source"
    if sha256((source / "agent.py").read_bytes()).hexdigest() != BASE:
        raise ValueError("Different contestant source")
    dest = target / "source"
    shutil.copytree(source, dest, ignore=shutil.ignore_patterns("__pycache__", "*.so"))
    (target / "kit").symlink_to((released / "kit").resolve(), target_is_directory=True)
    agent = dest / "agent.py"
    old = agent.read_text()
    if old.count(OLD) != 1:
        raise ValueError("Unexpected agent constructor")
    agent.write_text(old.replace(OLD, NEW))
    notebook = target / "sdcp-contest.ipynb"
    subprocess.run([sys.executable, "build_submission.py", notebook.resolve()], cwd=dest, check=True)
    return {"agent": sha256(agent.read_bytes()).hexdigest(), "notebook": sha256(notebook.read_bytes()).hexdigest()}


if __name__ == "__main__":
    print(json.dumps(build(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()), indent=2))
