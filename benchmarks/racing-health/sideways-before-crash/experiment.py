"""Play one frozen two-minute experiment on the public Off Line road."""

import sys

from choices import CASES, HERE, ROAD, SEED

sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from race import build_case, read
from registered_reply import registered_intervention, registered_main

PARENT = HERE.parent / "narrow-edge-width"


__all__ = ["CASES", "HERE", "PARENT", "ROAD", "SEED", "build_case", "intervention", "read"]


def intervention(case):
    return registered_intervention(HERE, case)


if __name__ == "__main__":
    registered_main(HERE, ROAD, SEED, CASES, PARENT, __file__)
