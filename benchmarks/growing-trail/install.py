"""Register the timed Snake notebook using the existing contest registry installer."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "unfamiliar-paddle"))
from select_notebook import register


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "notebook", "stage", "circuit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("host", choices=("mac", "linux"))
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    print(
        json.dumps(
            register(
                args.project,
                args.notebook,
                args.stage,
                args.circuit,
                HERE,
                args.host,
                args.check,
                identity_file="early-identity.json",
                module="growing_trail.py",
                stage_file="early-identity.json",
                receipt_prefix="growing-trail",
            ),
            indent=2,
        )
    )
