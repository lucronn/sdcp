"""Run this host's project suite against materialized candidate files."""

import ast
import hashlib
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

project, kit, scratch = map(Path, sys.argv[1:])
target = scratch / "candidate-project"
target.mkdir(exist_ok=True)
for path in project.iterdir():
    if path.is_file() and path.suffix in (".py", ".c", ".so", ".html", ".png", ".json"):
        shutil.copy2(path, target / path.name)
for name in ("tests", "practice_assets"):
    shutil.copytree(
        project / name,
        target / name,
        ignore=shutil.ignore_patterns("__pycache__"),
        dirs_exist_ok=True,
    )
for path in (scratch / "trial").iterdir():
    if path.suffix in (".py", ".so"):
        shutil.copy2(path, target / path.name)
notebook = json.loads((scratch / "candidate.ipynb").read_bytes())
cell = next(c for c in notebook["cells"] if c["id"] == "native-helpers")
[node] = [
    n
    for n in ast.walk(ast.parse("".join(cell["source"])))
    if isinstance(n, ast.Call)
    and isinstance(n.func, ast.Name)
    and n.func.id == "build_native_helpers"
]
(target / "jpeg_rows.c").write_text(ast.literal_eval(node.args[0])["jpeg_rows_v1.so"])
ids = json.loads((scratch / "identity.json").read_bytes())
assert all(
    hashlib.sha256((target / k).read_bytes()).hexdigest() == v
    for k, v in ids["candidate_sources"].items()
)
env = dict(
    os.environ,
    PYTHONPATH=os.pathsep.join(map(str, (target, kit))),
    GGA_ROOT=str(kit),
    PYTHONDONTWRITEBYTECODE="1",
)
completed = subprocess.run(
    [sys.executable, "-m", "unittest", "discover", "-s", "tests"], cwd=target, env=env
)
sys.exit(completed.returncode)
