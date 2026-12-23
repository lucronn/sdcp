"""Play the registered shorter lateral escape on either practice road."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
PARENT = HEALTH / "paired-refill-route"
PREVIOUS = HEALTH / "sideways-before-up"
sys.path.insert(0, str(HEALTH / "right-turn-clearance"))
from race import read
from registered_reply import registered_intervention, registered_main

ROADS = ("held2", "held5")
ROLES = ("control", "one", "two")
CASES = tuple(role + "-" + road for road in ROADS for role in ROLES)


def course(case):
    _, road = case.split("-")
    return road, read(HERE / "targets.json")[road]


def intervention(case):
    return registered_intervention(
        HERE, "control" if case.startswith("control-") else case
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
