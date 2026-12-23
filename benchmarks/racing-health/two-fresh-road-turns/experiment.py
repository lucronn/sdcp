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
SPEED_ROADS = {
    "ranked-target": ("pair14", 507116),
    "ranked-clean": ("descent1", 160215),
}


def course(case):
    if case in SPEED_ROADS:
        return SPEED_ROADS[case]
    road = case.split("-")[1]
    return road, TARGETS[road]["seed"]


def intervention(case):
    if case in SPEED_ROADS:
        from speed_notebook import source

        return source("ranked")
    return registered_intervention(
        HERE, "control" if case.startswith("selected-") else case
    )


if __name__ == "__main__":
    registered_main(
        HERE,
        None,
        None,
        CASES + tuple(SPEED_ROADS),
        PARENT,
        __file__,
        intervention=intervention,
        course=course,
    )
