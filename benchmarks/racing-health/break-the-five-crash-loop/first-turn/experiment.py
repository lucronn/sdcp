"""Test the first observed Mac move that differed on the same Ubuntu practice road."""

from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "right-turn-clearance"))
from registered_reply import registered_intervention, registered_main


def intervention(case):
    return registered_intervention(HERE, case)


if __name__ == "__main__":
    registered_main(
        HERE, "corner2", 523103, ("control", "mac-turn"), HERE.parent, __file__
    )
