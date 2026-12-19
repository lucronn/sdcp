"""Compare a fresh dated run with the original 4,266-point notebook on every scheduled turn."""
import argparse
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-flower-rescue"))
from dated import DATES, compare_games, read_game


def relay_summary(previous, current, prefix):
    changes, repeats = [], []
    prior_image = None
    for left, right in zip(previous[:prefix], current[:prefix], strict=True):
        assert left["frame"] == right["frame"] and left["image_sha256"] == right["image_sha256"]
        assert (left["tool"], left["params"]) == (right["tool"], right["params"])
        pairs = changes if right["image_sha256"] != prior_image else repeats
        pairs.append((left["relay_ms"], right["relay_ms"]))
        prior_image = right["image_sha256"]
    def timings(values):
        return dict(median_ms=round(median(values), 3), p95_ms=sorted(values)[ceil(.95*len(values))-1])
    return {name: dict(turns=len(pairs), reference=timings([r[0] for r in pairs]),
                       trial=timings([r[1] for r in pairs]))
            for name, pairs in (("changed_jpeg", changes), ("repeated_jpeg", repeats)) if pairs}


def compare(name, folder):
    ids = json.loads((HERE / "identity.json").read_bytes())
    day, threshold = DATES[name]
    if name == "july":
        threshold = 4266
    original = HERE.parent / "maze-intercept-exit" / ("mac-" + name)
    parent, old = read_game(original, day, ids["parent"], ids["parent_agent"])
    assert parent["peak"] == threshold and parent["clean"]
    trial, new = read_game(folder, day, ids["candidate"], ids["candidate_agent"])
    result = compare_games(day, threshold, parent, old, trial, new)
    if name == "july":
        result["matched_prefix_round_trip"] = relay_summary(old, new, result["identical_starting_pictures_and_actions"])
    result["reference"] = result.pop("selected")
    difference = result["first_difference"]
    if difference:
        for key in ("selected", "selected_received"):
            if key in difference:
                difference[key.replace("selected", "reference")] = difference.pop(key)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("date", choices=DATES)
    parser.add_argument("folder", nargs="?", type=Path)
    args = parser.parse_args()
    print(json.dumps(compare(args.date, args.folder or HERE / args.date), indent=2))
