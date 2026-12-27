"""Apply the registered follow-up criteria to the new and previous first attempts."""
import json
from pathlib import Path
from runpy import run_path
import sys

from native import FRESH, SEEDS, STRIPE

earlier = run_path(str(STRIPE / "verify.py"))
ROLES = earlier["ROLES"]
read = earlier["read"]


def check_game(folder, run, case, source, kit):
    audit = earlier["audit_record"](folder, run, case, source, kit, study=STRIPE, seeds=SEEDS)
    assert run["game"] == "off_line"
    return audit


def compare_pair(folder, game):
    pair = earlier["compare_pair"](folder, game, study=STRIPE, seeds=SEEDS)
    peaks = []
    for role in ROLES:
        record = read(folder / f"{role}-{game}.json")
        audit = read(folder / f"{role}-{game}.audit.json")
        race = audit["race"]
        peaks.append(race["best"])
        pair["passed"] = (
            pair["passed"] and audit["pictures_verified"] == 11996
            and race["peak_picture_verified"]
            and race["completed_scores"] == record["race"]["crash_scores"]
            and race["best"] == record["peak"]["picture"]["score"]
        )
    pair["all_picture_peaks"] = peaks
    pair["scores_agree"] = pair["scores"] == peaks
    pair["passed"] = pair["passed"] and pair["scores_agree"]
    return pair


def compare(root):
    prior = earlier["compare"](STRIPE / "results")
    prior["order"] = list(prior["order"])
    assert prior == read(STRIPE / "results/qualification.json")
    previous = [*prior["roads"].values(), *prior["starters"].values()]
    roads = {case: compare_pair(root / case, "off_line") for case in SEEDS}
    openings = [road["opening"] for road in (*prior["roads"].values(), *roads.values())]
    distinct = all(openings) and len(set(openings)) == len(openings)
    known = read(STRIPE.parent / "one-step-in-reserve/results/a/selected-off_line.json")
    repeat = read(root / "repeat/selected-off_line.json")
    reproduced = all(known[k] == repeat[k] for k in ("notebook", "actions_sha256", "race"))
    wins = [case for case in FRESH if roads[case]["scores"][1] > roads[case]["scores"][0]]
    previous_passed = all(pair["passed"] for pair in previous)
    passed = previous_passed and distinct and reproduced and bool(wins) and all(
        road["passed"] for road in roads.values())
    return dict(order=ROLES, earlier_pairs_passed=previous_passed, earlier_qualified=prior["qualified"],
                distinct_openings=distinct, known_release_reproduced=reproduced, roads=roads,
                fresh_wins=wins, qualified=passed)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()), indent=2))
