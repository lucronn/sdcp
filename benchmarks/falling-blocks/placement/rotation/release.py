"""Preview or install the qualified build, or verify the active contest registry link."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
sys.path[:0] = [
    str(BENCHMARKS / "unfamiliar-paddle"),
    str(BENCHMARKS / "growing-trail/long-games"),
]
from check_selection import snapshot
from select_notebook import register


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preview", "install", "snapshot"))
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("project", type=Path)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    if args.mode == "snapshot":
        selected = json.loads((HERE / "qualification.json").read_bytes())[
            "selection_supported"
        ]
        receipt = snapshot(
            args.project,
            args.host,
            "block-rotation" if selected else "vacated-trail",
            args.run / "rebuilt-current.ipynb",
        )
    else:
        build = args.run if args.host == "mac" else args.run / "qualified-source"
        receipt = register(
            args.project,
            build / "rotation.ipynb",
            build / "stage",
            args.run / (args.host + "-trial"),
            HERE,
            args.host,
            args.mode == "preview",
            identity_file="release-identity.json",
            module="falling_blocks.py",
            stage_file="release-identity.json",
            receipt_prefix="block-rotation",
            circuits_file="ordinary.json",
        )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
