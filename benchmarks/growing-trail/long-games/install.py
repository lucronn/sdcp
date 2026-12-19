"""Register the qualified long-game Snake notebook using the existing contest registry installer."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "unfamiliar-paddle"))
from select_notebook import register


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "notebook", "stage", "circuit"):
        cli.add_argument(name, type=Path)
    cli.add_argument("host", choices=("mac", "linux"))
    cli.add_argument("--check", action="store_true")
    cli.add_argument(
        "--vacated",
        action="store_true",
        help="Install the qualified vacated-square trial",
    )
    args = cli.parse_args()
    study = HERE.parent / "vacated" if args.vacated else HERE
    print(
        json.dumps(
            register(
                args.project,
                args.notebook,
                args.stage,
                args.circuit,
                study,
                args.host,
                args.check,
                identity_file="identity.json",
                module="growing_trail.py",
                stage_file="identity.json",
                receipt_prefix="vacated-trail" if args.vacated else "long-trail",
                circuits_file="ordinary.json",
            ),
            indent=2,
        )
    )
