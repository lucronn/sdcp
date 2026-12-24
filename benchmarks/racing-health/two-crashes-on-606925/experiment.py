"""Run the selected control or one of its two isolated steering experiments on road 606925."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "right-turn-clearance"))
from race import build_case
from registered_reply import registered_intervention, registered_main

CASES = ("control", "first-life", "second-life")
ROAD = "width05"
SEED = 606925


def intervention(case):
    return registered_intervention(HERE, case)


if __name__ == "__main__":
    registered_main(HERE, ROAD, SEED, CASES, HERE, __file__)
