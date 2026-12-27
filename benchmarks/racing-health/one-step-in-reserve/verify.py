"""Check the four measured courses and the independent starter controls."""
from functools import partial
import json
from pathlib import Path
from runpy import run_path
import sys

from native import HERE, SEEDS

shared = run_path(str(HERE.parent/"late-departures/verify.py"))
STARTERS = shared["STARTERS"]
ROLES = shared["ROLES"]
ROADS = ("crash", "stock", "a", "b")
check_game = partial(shared["check_game"], study=HERE, seeds=SEEDS)


def compare_pair(folder, game):
    result = shared["compare_pair"](folder, game, study=HERE, seeds=SEEDS, require_stock_gain=False)
    if game != "off_line":
        return result
    first = []
    for role in ROLES:
        audit = shared["read"](folder/f"{role}-{game}.audit.json")
        crashes = audit["race"]["crashes"]
        first.append(crashes[0]["frame"] if crashes else None)
    result["first_crash"] = first
    if folder.name == "crash":
        old, new = result["scores"]
        result["rescue"] = first[0] == 6706 and first[1] is None and new > old
        result["passed"] = result["passed"] and result["rescue"]
    return result


def compare(root):
    roads = {course: compare_pair(root/course, "off_line") for course in ROADS}
    assert all(r["opening"] for r in roads.values())
    assert len({r["opening"] for r in roads.values()}) == len(roads)
    starters = {game: compare_pair(root/"starters", game) for game in STARTERS}
    gain = any(r["scores"][1] > r["scores"][0] or r["crashes"][1] < r["crashes"][0]
               for r in (roads["a"], roads["b"]))
    passed = gain and all(r["passed"] for r in [*roads.values(), *starters.values()])
    return dict(order=ROLES, roads=roads, starters=starters, held_out_gain=gain, qualified=passed)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2))
