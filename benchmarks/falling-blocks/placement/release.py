"""Preview and install the qualified notebook or read the active contest registry."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[1]
sys.path[:0] = [
    str(BENCHMARKS / "unfamiliar-paddle"),
    str(BENCHMARKS / "growing-trail/long-games"),
]
from select_notebook import register
from check_selection import snapshot


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("preview", "install", "snapshot"))
    cli.add_argument("host", choices=("mac", "linux"))
    cli.add_argument("project", type=Path)
    cli.add_argument("run", type=Path)
    args = cli.parse_args()
    if args.mode == "snapshot":
        selected = json.loads((HERE / "qualification.json").read_bytes())[
            "selection_supported"
        ]
        result = snapshot(
            args.project,
            args.host,
            "falling-blocks" if selected else "vacated-trail",
            args.run / "rebuilt-selected.ipynb",
        )
    else:
        result = register(
            args.project,
            args.run / "trial.ipynb",
            args.run / "stage",
            args.run / (args.host + "-trial"),
            HERE,
            args.host,
            args.mode == "preview",
            identity_file="identity.json",
            module="falling_blocks.py",
            stage_file="identity.json",
            receipt_prefix="falling-blocks",
            circuits_file="ordinary.json",
        )
    print(json.dumps(result, indent=2))
