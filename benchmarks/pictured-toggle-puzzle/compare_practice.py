"""Compare ordinary July 23 turns, preserving mismatched observations and controls."""
import gzip
import json
from pathlib import Path
import sys


def compare(baseline, trial):
    with gzip.open(baseline / "circuit.json.gz") as stream:
        previous = json.load(stream)
    with gzip.open(trial / "circuit.json.gz") as stream:
        current = json.load(stream)
    assert previous["date"] == current["date"] == "2026-07-23"
    assert previous["order"] == current["order"]
    report = {}
    for name in previous["order"]:
        a, b = (data["games"][name] for data in (previous, current))
        assert a["receipt"]["seed"] == b["receipt"]["seed"]
        assert a["receipt"]["game_s"] == b["receipt"]["game_s"] == 30
        old, new = ({r["frame"]: r for r in game["turns"]} for game in (a, b))
        common = sorted(old.keys() & new.keys())
        same = [f for f in common if old[f]["image_sha256"] == new[f]["image_sha256"]]
        different = [f for f in same if (old[f]["tool"], old[f]["params"]) !=
                     (new[f]["tool"], new[f]["params"])]
        report[name] = {
            "shared_times": len(common), "same_game_picture": len(same),
            "same_control_on_same_picture": len(same) - len(different),
            "different_control_on_same_picture": different,
            "only_in_baseline": sorted(old.keys() - new.keys()),
            "only_in_trial": sorted(new.keys() - old.keys()),
        }
    return {"selected_notebook": previous["notebook"], "trial_notebook": current["notebook"], "games": report}


if __name__ == "__main__":
    print(json.dumps(compare(*map(Path, sys.argv[1:])), indent=2))
