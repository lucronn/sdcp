"""Test withholding movement while preserving the released player's route bookkeeping."""

from argparse import ArgumentParser
import json
from pathlib import Path

from trial import build, play


def prepare(root):
    source = (root / "released/source").resolve()
    kit = (root / "released/kit").resolve()
    prior = "                keys = self.movement(self.last_ship, red, wings, blue, drift, shield=shield)"
    revised = prior.replace("keys =", "planned =") + "\n                keys = planned if ship is not None else ()"
    identity = json.loads((root / "identity.json").read_text())
    identity["waypoint"] = build(root / "waypoint", source, kit, ((prior, revised),))
    (root / "waypoint-identity.json").write_text(json.dumps(identity, indent=2) + "\n")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--prepare", action="store_true")
    args = cli.parse_args()
    root = args.root.resolve()
    if args.prepare:
        prepare(root)
    else:
        play(root, (("fresh", "waypoint"), ("stock", "waypoint")), "waypoint-identity.json")
