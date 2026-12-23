"""Run one of the two registered right-key omissions or the selected control."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from race import build_case, read
from registered_reply import registered_intervention, registered_main

ROAD = "pair14"
SEED = 507116
PARENT = HERE.parent / "paired-refill-route"
CASES = ("control", "first", "fifth", "escape-first", "escape-fifth")


__all__ = [
    "CASES",
    "HERE",
    "PARENT",
    "ROAD",
    "SEED",
    "build_case",
    "intervention",
    "read",
]


def intervention(case):
    return registered_intervention(HERE, case)


if __name__ == "__main__":
    registered_main(HERE, ROAD, SEED, CASES, PARENT, __file__)
