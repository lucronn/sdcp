"""Play a control or one registered steering reply on either of the two fresh courses."""

import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PARENT = HEALTH / "paired-refill-route"
PRIOR = HEALTH / "hold-the-racing-escape"
sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from race import read
from registered_reply import registered_intervention, registered_main

TARGETS = read(PRIOR / "next-turns.json")
CASES = tuple(role + "-" + road for road in TARGETS for role in ("selected", "turn"))


def course(case):
    road = case.split("-")[1]
    return road, TARGETS[road]["seed"]


def intervention(case):
    return registered_intervention(
        HERE, "control" if case.startswith("selected-") else case
    )


if __name__ == "__main__":
    registered_main(
        HERE,
        None,
        None,
        CASES,
        PARENT,
        __file__,
        intervention=intervention,
        course=course,
    )
