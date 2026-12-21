"""Play the two frozen test seeds in opposite arm orders."""
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys

study, project, official = map(Path, sys.argv[1:])
freeze = json.loads((study / "freeze.json").read_bytes())
books = {"parent": study / "parent-rebuilt.ipynb", "candidate": study / "candidate.ipynb"}
for name, book in books.items():
    assert hashlib.sha256(book.read_bytes()).hexdigest() == freeze[name]
for order, salt in zip(freeze["order"], freeze["salts"], strict=True):
    case, *arms = order
    for arm in arms:
        label = f"{case}-{arm}"
        print(label, flush=True)
        with (study / (label + ".log")).open("x") as log:
            subprocess.run(
                [sys.executable, study / "capture.py", project, books[arm], official,
                 study / label, salt],
                stdout=log, stderr=subprocess.STDOUT, check=True,
                env=dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1"),
            )
        receipt = json.loads((study / label / "practice.json").read_bytes())
        print(label, receipt["steps"], receipt["practice_score"]["value"], flush=True)
