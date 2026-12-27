"""Reconcile the two independent March 4 organizer games, including original request bytes."""
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from live import compare

DAY = "2032-03-04"
SALT = "cave-dig-march04-v1"


def march(root, kit):
    result = compare(root, kit, HERE, day=DAY, salt=SALT, seconds=30)
    assert result["matching_moves"] == 149 and result["matching_pictures"] == 596
    assert result["same_pictured_outcome"]
    for role in ("selected", "trial"):
        assert result[role]["confirmed_previous_actions"] == 148
    return result


if __name__ == "__main__":
    print(json.dumps(march(*map(Path, sys.argv[1:])), indent=2))
