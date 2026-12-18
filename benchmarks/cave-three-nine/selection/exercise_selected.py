"""Start a normal cave game from the installed registry link and record what it served."""

import json
import os
import subprocess
import sys
from hashlib import sha256
from pathlib import Path


def game(project, root, official, host):
    ids = json.loads((root / "identity.json").read_bytes())
    expected = ids["candidate"]
    registry = project / "runs/verified-notebooks"
    link = registry / "current.ipynb"
    path = str(link.readlink())
    assert (
        path == "by-sha256/" + expected + ".ipynb"
        and sha256(link.read_bytes()).hexdigest() == expected
    )
    observer = sha256((project / "cave_practice_digits.py").read_bytes()).hexdigest()
    assert observer == ids["candidate_observer"]
    run = root / (host + "-installed")
    env = dict(
        os.environ,
        PYTHONDONTWRITEBYTECODE="1",
        LP_NUM_THREADS="1",
        POLARS_MAX_THREADS="1",
    )
    with (root / (run.name + ".log")).open("x") as log:
        subprocess.run(
            [
                sys.executable,
                str(project / "practice_notebook.py"),
                str(link),
                str(run),
                "--official",
                str(official),
                "--game",
                "cavebots",
                "--minutes",
                ".5",
                "--practice-date",
                "2026-03-11",
                "--profile-decisions",
                "--reuse-tool-catalog",
                "--hash-frames",
                "--cave-digs",
            ],
            env=env,
            stdout=log,
            stderr=subprocess.STDOUT,
            check=True,
        )
    practice = (run / "practice.json").read_bytes()
    ep = json.loads(practice)
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    source = sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    assert (
        str(link.readlink()) == path
        and sha256(link.read_bytes()).hexdigest() == expected
    )
    assert (
        ep["notebook_sha256"] == ready["notebook_sha256"] == expected
        and source == ep["source_sha256"] == ids["candidate_agent"]
    )
    return {
        "host": host,
        "entry": "runs/verified-notebooks/current.ipynb",
        "target": path,
        "served_notebook": expected,
        "served_agent": source,
        "observer": observer,
        "practice_sha256": sha256(practice).hexdigest(),
    }


if __name__ == "__main__":
    project, root, kit = map(Path, sys.argv[1:4])
    print(json.dumps(game(project, root, kit, sys.argv[4]), indent=2))
