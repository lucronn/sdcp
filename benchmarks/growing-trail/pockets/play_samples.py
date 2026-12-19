"""Play both frozen notebooks through four fresh standard organizer games on one host."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def run(project, work, kit, control, trial, packer, host):
    ids = json.loads((HERE / "identity.json").read_bytes())
    for role, book, expected in (
        ("control", control, ids["parent"]),
        ("trial", trial, ids["candidate"]),
    ):
        assert sha256(book.read_bytes()).hexdigest() == expected
        output = work / f"{host}-{role}"
        if not (output / "practice.json").is_file():
            with (work / f"{host}-{role}.log").open("x") as log:
                subprocess.run(
                    [
                        sys.executable,
                        str(project / "practice_notebook.py"),
                        str(book),
                        str(output),
                        "--official",
                        str(kit),
                        "--games",
                        "all",
                        "--minutes",
                        ".5",
                        "--practice-date",
                        "2026-07-23",
                        "--hash-frames",
                        "--reuse-tool-catalog",
                        "--profile-decisions",
                    ],
                    cwd=project,
                    env=dict(os.environ, GGA_PER_GAME_CAP_S="340"),
                    stdout=log,
                    stderr=subprocess.STDOUT,
                    check=True,
                )
        report = json.loads((output / "practice.json").read_bytes())
        assert report["notebook_sha256"] == expected and len(report["episodes"]) == 4
        dest = work / f"{host}-{role}.tar.xz"
        if not dest.exists():
            subprocess.run(
                [sys.executable, str(packer), str(output), str(dest)], check=True
            )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("project", "work", "kit", "control", "trial", "packer"):
        p.add_argument(key, type=Path)
    p.add_argument("host", choices=("mac", "linux"))
    run(**vars(p.parse_args()))
