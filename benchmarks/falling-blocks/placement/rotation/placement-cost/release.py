"""Use the regular registry lock and verify the selected immutable notebook."""

import argparse
import json
from pathlib import Path
import sys

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("mode", choices=("preview", "install", "snapshot"))
    parser.add_argument("host", choices=("mac", "linux"))
    for name in ("project", "work", "proof", "benchmarks"):
        parser.add_argument(name, type=Path)
    a = parser.parse_args()
    sys.path[:0] = [
        str(a.benchmarks / "unfamiliar-paddle"),
        str(a.benchmarks / "growing-trail/long-games"),
    ]
    from select_notebook import register
    from check_selection import snapshot

    decision = json.loads((a.proof / "qualification.json").read_bytes())
    if a.mode == "snapshot":
        prefix = (
            "block-landing-cost"
            if decision["selection_supported"]
            else "block-rotation"
        )
        receipt = snapshot(a.project, a.host, prefix, a.work / "rebuilt-active.ipynb")
    else:
        receipt = register(
            a.project,
            a.work / "candidate.ipynb",
            a.work / "project",
            a.work / (a.host + "-trial"),
            a.proof,
            a.host,
            a.mode == "preview",
            identity_file="release-identity.json",
            module="falling_blocks.py",
            stage_file="release-identity.json",
            receipt_prefix="block-landing-cost",
            circuits_file="ordinary.json",
        )
    print(json.dumps(receipt, indent=2))


if __name__ == "__main__":
    main()
