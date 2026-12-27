"""Audit an original game and apply the registered comparison to all six pairs."""
import json
from pathlib import Path
import sys

from runpy import run_path

HERE = Path(__file__).resolve().parent
SEEDS = run_path(str(HERE/"native.py"))["SEEDS"]

sys.path.insert(0, str(HERE.parent/"queued-refill"))
from audit_game import audit, read
from race import BASE

STARTERS = ("blarglike", "cavebots", "asteroid_capitalist")
ROADS = ("stock", "a", "b")
ROLES = ("selected", "trial")


def audit_record(folder, run, case, source, kit, *, study=HERE, seeds=SEEDS):
    game = run["game"]
    assert case in seeds and game in (STARTERS if case == "starters" else ("off_line",))
    result = audit(folder, run, kit, source, trial_dir=study)
    assert run["day"] == "2026-12-27"
    assert result["notebook"] == run["replay"]["notebook"]
    assert run["decisions"] == result["decisions"] and result["confirmed_receipts"] == run["receipts"]
    assert read(folder.parent/"replay"/"comparison.json") == run["replay"]
    if game == "off_line":
        from practice_racing_course import racing_course

        with racing_course(kit, "off_line", seeds[case]) as (_, expected):
            layout = read(folder/"layout.json") if (folder/"layout.json").is_file() else None
            assert layout == run["race"]["course"] == expected
        assert read(folder/"practice.json")["racing_opening"]["layout_sha256"] == run["race"]["opening"]
        assert run["race"]["score"] == run["peak"]
    return result


def check_game(folder, run, case, source, kit, *, study=HERE, seeds=SEEDS):
    result = audit_record(folder, run, case, source, kit, study=study, seeds=seeds)
    if run["game"] == "off_line":
        assert run["peak"]["picture"]["score"] == result["race"]["best"]
        assert result["race"]["completed_scores"] == run["race"]["crash_scores"]
        assert result["race"]["agrees_with_recorded_game"]
    return result


def compare_pair(folder, game, *, study=HERE, seeds=SEEDS, require_stock_gain=True):
    runs = [read(folder/f"{role}-{game}.json") for role in ROLES]
    audits = [read(folder/f"{role}-{game}.audit.json") for role in ROLES]
    racing = game == "off_line"
    seconds = 600 if racing else 30
    expected = seconds * 5 - 1
    for role, package, run, check in zip(ROLES, (BASE, study), runs, audits):
        assert run["notebook"] == check["notebook"] == read(package/"package.json")["notebook"]
        assert run["role"] == check["role"] == role and run["game"] == check["game"] == game
        assert run["actions_sha256"] == check["actions_sha256"]
    assert runs[0]["seed"] == runs[1]["seed"]
    complete = all(
        check["clean_clock"] and check["decisions"] == run["decisions"] == expected
        and check["confirmed_receipts"] == run["receipts"] == expected-1 and run["seconds"] == seconds
        and not any(run[k] for k in ("dropped", "refused", "errors", "missed"))
        for check, run in zip(audits, runs)
    )
    scores = [run["peak"]["value"] for run in runs]
    same_actions = audits[0]["actions_sha256"] == audits[1]["actions_sha256"]
    same_images = audits[0]["decision_images_sha256"] == audits[1]["decision_images_sha256"]
    card = dict(complete=complete, scores=scores, decisions=[r["decisions"] for r in runs],
                identical_controls=same_actions, identical_decision_pictures=same_images)
    if not racing:
        fields = ("value", "unit", "evidence", "lower_bound")
        matched = (scores[0] is not None and all(runs[0]["peak"][k] == runs[1]["peak"][k] for k in fields)
                   and runs[0]["organizer_output"] == runs[1]["organizer_output"] and runs[0]["raw"] == runs[1]["raw"])
        return dict(**card, same_score=matched, passed=complete and matched and same_actions and same_images)

    left, right = [item["race"] for item in runs]
    assert left["opening"] == right["opening"] and left["course"] == right["course"]
    layout = left["course"]
    assert (layout["seed"] if layout else None) == seeds[folder.name]
    crashes = [len(a["race"]["crashes"]) for a in audits]
    green = [a["race"]["stripe"].get("green",0) for a in audits]
    passed = (complete and all(a["race"]["agrees_with_recorded_game"] for a in audits)
              and scores[1] >= scores[0] and crashes[1] <= crashes[0])
    if require_stock_gain and folder.name == "stock":
        passed = (passed and scores[1] > scores[0] and scores[1] >= 3530 and green[1] > green[0]
                  and green[1] >= 11745 and crashes[1] == 0)
    return dict(**card, course=layout, opening=left["opening"], crashes=crashes, green=green, passed=passed)


def compare(root):
    roads = {case: compare_pair(root/case, "off_line") for case in ROADS}
    assert len({r["opening"] for r in roads.values()}) == 3
    starters = {game: compare_pair(root/"starters", game) for game in STARTERS}
    gain = any(roads[name]["scores"][1] > roads[name]["scores"][0] for name in ("a","b"))
    passed = gain and all(r["passed"] for r in [*roads.values(), *starters.values()])
    return dict(order=ROLES, roads=roads, starters=starters, held_out_gain=gain, qualified=passed)


if __name__ == "__main__":
    print(json.dumps(compare(Path(sys.argv[1]).resolve()),indent=2))
