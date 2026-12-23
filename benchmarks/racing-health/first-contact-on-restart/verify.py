"""Rebuild the registered notebooks and reproduce their contact and survival measurements."""

import subprocess
import sys
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

from experiment import CASES, HERE, PARENT, ROAD, intervention, read
from registered_verification import verify_runs


def verify(assets, source, kit, output):
    pins = read(
        HERE.parents[1] / "submission-output/public-roster/hosted-linux/inputs.json"
    )
    for name, digest in pins["files"].items():
        with (kit / name).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == digest
    verify_runs(
        assets,
        source,
        kit,
        output,
        study=HERE,
        parent=PARENT,
        cases=CASES,
        road=ROAD,
        intervention=intervention,
        measurement="measure.py",
    )
    original = output / "original" / (ROAD + "-release")
    for case in CASES:
        subprocess.run(
            [
                sys.executable,
                HERE / "replay_opening.py",
                case,
                original,
                output / "pins" / case / "player",
                kit,
            ],
            check=True,
        )
    subprocess.run(
        [
            sys.executable,
            HERE / "clearance.py",
            original,
            output / "pins/control/player",
            kit,
            "--check",
        ],
        check=True,
    )
    subprocess.run(
        [
            sys.executable,
            HERE / "life_openings.py",
            output,
            output / "pins/control/player",
            kit,
            "--check",
        ],
        check=True,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for n in ("assets", "source", "kit", "new_output"):
        cli.add_argument(n, type=Path)
    a = cli.parse_args()
    verify(
        *(getattr(a, n).resolve() for n in ("assets", "source", "kit", "new_output"))
    )
