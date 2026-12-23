"""Run the six registered first attempts with the three frozen notebooks."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from trial import digest

LANES = (
    (("e", "released"), ("f", "held")),
    (("e", "held"), ("f", "clearance")),
    (("f", "released"), ("e", "clearance")),
)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("lane", type=int, choices=range(3))
    args = cli.parse_args()
    root = args.root.resolve()
    identities = json.loads((root / "identity.json").read_bytes())
    for course, name in LANES[args.lane]:
        stage = root / name
        assert digest(stage / "sdcp-contest.ipynb") == identities[name]["notebook"]
        assert digest(stage / "source/agent.py") == identities[name]["agent"]
        output = root / f"fresh-{course}-{name}"
        with (root / (output.name + ".log")).open("x") as log:
            subprocess.run(
                [
                    sys.executable,
                    HERE.parents[1] / "capture.py",
                    stage,
                    output,
                    "--minutes",
                    "2",
                    "--seed-salt",
                    "held-clearance-" + course,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
