"""Record the registered four-game qualification through the ordinary practice entry point."""

import json
import os
import subprocess
import sys
from pathlib import Path
from hashlib import sha256

project, study, official, host = (
    Path(sys.argv[1]),
    Path(sys.argv[2]),
    Path(sys.argv[3]),
    sys.argv[4],
)
book = study / "landing.ipynb"
assert (
    sha256(book.read_bytes()).hexdigest()
    == json.loads((study / "landing.json").read_bytes())["notebook"]
)
name = host + "-public"
dest = study / name
assert not dest.exists()
command = [
    sys.executable,
    project / "practice_notebook.py",
    book,
    dest,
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
with (study / (name + ".log")).open("x") as log:
    result = subprocess.run(
        command,
        stdout=log,
        stderr=subprocess.STDOUT,
        env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
    )
(study / (name + "-exit.json")).write_text(
    json.dumps(dict(case=name, exit=result.returncode)) + "\n"
)
sys.exit(result.returncode)
