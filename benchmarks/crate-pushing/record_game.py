"""Preserve a finished game and replay every published action in the served notebook."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from score import audit

HERE = Path(__file__).resolve().parent
MERGE = HERE.parent / "animated-number-merge"
sys.path.insert(0, str(MERGE))
from pack_game import pack


def record(run, kit, destination, role, *, identity=None):
    destination.mkdir(parents=True, exist_ok=True)
    if identity is None:
        identity = json.loads((HERE / "identity.json").read_bytes())[role]
    score = audit(run)
    assert score["notebook"] == identity
    replay = json.loads(
        subprocess.check_output(
            [
                sys.executable,
                str(MERGE / "benchmark.py"),
                str(run),
                str(kit),
                "--worker",
                str(run / "notebook"),
                "--compare-until-change",
            ]
        )
    )
    assert replay == dict(matching_prefix=score["replies"], first_change=None)
    for filename, value in [("replayed.json", replay), ("score.json", score)]:
        (destination / filename).write_text(json.dumps(value, indent=2) + "\n")
    pack(run, destination, destination / "game.tar.gz", identity)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("run", "kit", "destination"):
        cli.add_argument(name, type=lambda p: Path(p).resolve())
    cli.add_argument("role", choices=("installed", "trial"))
    cli.add_argument("--identity", help="SHA-256 of the frozen notebook in a subsequent study")
    record(**vars(cli.parse_args()))
