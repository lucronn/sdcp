"""Run the frozen notebook through all four public practice games on the registered date."""

import json
import os
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

project, study, official = map(Path, sys.argv[1:4])
host = sys.argv[4]
book = study / "candidate.ipynb"
assert (
    sha256(book.read_bytes()).hexdigest()
    == json.loads((study / "identity.json").read_bytes())["candidate"]
)
tag = host + "-public"
run = study / tag
assert not run.exists()
cmd = [
    sys.executable,
    project / "practice_notebook.py",
    book,
    run,
    "--official",
    official,
    "--games",
    "all",
    "--minutes",
    "0.5",
    "--practice-date",
    "2026-07-23",
    "--hash-frames",
    "--reuse-tool-catalog",
    "--profile-gc",
]
with (study / (tag + ".log")).open("x") as log:
    result = subprocess.run(
        cmd,
        stdout=log,
        stderr=subprocess.STDOUT,
        env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
    )
(study / (tag + "-exit.json")).write_text(
    json.dumps(dict(case=tag, exit=result.returncode)) + "\n"
)
sys.exit(result.returncode)
