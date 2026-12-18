"""Run the host project suite against modules executed from the frozen trial notebook."""

import json
import os
import shutil
import subprocess
import sys
from hashlib import sha256
from pathlib import Path

root, project, kit = map(Path, sys.argv[1:])
stage = root / "candidate-project"
stage.mkdir()
for path in project.iterdir():
    if path.is_file() and path.suffix in (".py", ".c", ".so", ".html", ".json", ".png"):
        shutil.copy2(path, stage / path.name)
for name in ("tests", "practice_assets"):
    shutil.copytree(
        project / name, stage / name, ignore=shutil.ignore_patterns("__pycache__")
    )
for path in (root / "trial-runtime").iterdir():
    if path.is_file() and path.suffix in (".py", ".so"):
        shutil.copy2(path, stage / path.name)
identity = json.loads((root / "identity.json").read_bytes())
assert (
    sha256((stage / "agent.py").read_bytes()).hexdigest() == identity["candidate_agent"]
)
assert (
    sha256((root / "candidate.ipynb").read_bytes()).hexdigest() == identity["candidate"]
)
env = dict(
    os.environ,
    PYTHONPATH=os.pathsep.join(map(str, (stage, kit))),
    GGA_ROOT=str(kit),
    PYTHONDONTWRITEBYTECODE="1",
)
print(
    "Tested candidate",
    identity["candidate"],
    "agent",
    identity["candidate_agent"],
    flush=True,
)
sys.exit(
    subprocess.run(
        [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
        cwd=stage,
        env=env,
    ).returncode
)
