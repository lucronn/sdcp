"""Run the full existing project suite with exactly the trial's practice entry point."""

import sys
from pathlib import Path
from runpy import run_path
from shutil import copy2
from tempfile import TemporaryDirectory


def verify(project, trial, official, suite_script):
    with TemporaryDirectory() as d:
        stage = Path(d)
        for pattern in ("*.py", "*.c"):
            for p in project.glob(pattern):
                copy2(
                    trial / p.name if p.name == "practice_notebook.py" else p,
                    stage / p.name,
                )
        run_path(str(suite_script))["suite"](project, stage, official)


if __name__ == "__main__":
    verify(*(Path(x).resolve() for x in sys.argv[1:]))
