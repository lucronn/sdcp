"""Reconstruct the serial games and compare them with the registered conditions."""

import argparse
from datetime import datetime
import json
from pathlib import Path
import sys

from play import CASES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import CASES as EARLIER_CASES, read, score_pair

ROLES = ("released", "trial")


def check_order(path):
    rows = [json.loads(row) for row in path.read_bytes().splitlines()]
    expected = [f"{month}-{role}" for month, _, _, _, order in CASES for role in order]
    assert [row["name"] for row in rows] == expected
    end = None
    for row in rows:
        start = datetime.fromisoformat(row["started"])
        finish = datetime.fromisoformat(row["finished"])
        assert row["returncode"] == 0 and finish > start and (end is None or start >= end)
        end = finish


def delivery(folder, arm, duration):
    episode = read(folder / "practice.json")
    game, = read(folder / "gga_run_details.json")["per_game_results"]
    render = game["render_stats"]
    cadence = game["cadence_stats"]
    expected = duration * 5 - 1
    return (arm["clean"] and arm["turns"] == expected and arm["camera_frames"] == 4 * expected
            and not arm["delivery"]["missing_turn_frames"] and arm["delivery"]["drawn_frames"] == duration * 20
            and not any(episode[k] for k in ("agent_errors", "refused", "dropped"))
            and not any(cadence[k] for k in ("refused", "dropped", "replaced", "relaunches", "reloads"))
            and not render["input_timeouts"] and not render["hangs"] and not render["relaunch_reasons"])


def outcomes(pair):
    old, new = (pair[role] for role in ROLES)
    survival = None if None in (new["survival_s"], old["survival_s"]) else round(new["survival_s"] - old["survival_s"], 1)
    return dict(digs=new["excavations"] - old["excavations"],
                paid_buildings=len(new["purchases"]) - len(old["purchases"]), battle_seconds=survival)


def qualifies(delta, minimum_digs=0, minimum_buildings=0):
    return (delta["battle_seconds"] is not None and delta["battle_seconds"] >= 0
            and delta["digs"] >= minimum_digs and delta["paid_buildings"] >= minimum_buildings)


def scenery(first, second):
    return [dict(point=list(p), first=first[p], second=second[p])
            for p in sorted(first.keys() & second.keys()) if first[p] != second[p]]


def checked_pair(folder, prefix, day, salt, duration):
    pair, tiles = score_pair(folder, prefix, day, salt, duration, report_delivery=True)
    checks = {role: delivery(folder / (prefix + role), pair[role], duration) for role in ROLES}
    return pair, tiles, checks


def verdict(scores, boards, clean, november, schedule):
    check_order(schedule)
    archived = read(HERE.parent / "full-results.json")["pairs"]
    assert november == archived["nov"]
    openings = all(scores["aug"][role]["opening_battle"] == archived["aug"][role]["opening_battle"] for role in ROLES)
    different = {name: scenery(boards["july"], boards[name]) for name in ("aug", "nov")}
    deltas = {name: outcomes(pair) for name, pair in {**scores, "nov": november}.items()}
    conditions = {
        "every_game_complete": all(all(v.values()) for v in clean.values()),
        "original_august_opening": openings,
        "third_layout": all(different.values()),
        "august_five_more_digs_and_one_more_building_battle_preserved": qualifies(deltas["aug"], 5, 1),
        "july_outcomes_preserved": qualifies(deltas["july"]),
        "november_outcomes_preserved": qualifies(deltas["nov"]),
    }
    return dict(pairs=scores, prior_november={role: {
                    "turns": november[role]["turns"], "excavations": november[role]["excavations"],
                    "buildings": len(november[role]["purchases"]), "battle_s": november[role]["survival_s"],
                    "opening": november[role]["opening_battle"]} for role in ROLES},
                clean=clean, outcome_differences=deltas, fresh_tile_differences=different,
                conditions=conditions, qualifies_for_packaging=all(conditions.values()))


def read_games(games, previous, schedule):
    scores, boards, clean = {}, {}, {}
    for month, day, salt, duration, _ in CASES:
        scores[month], boards[month], clean[month] = checked_pair(games, month + "-", day, salt, duration)
    november, boards["nov"], clean["nov"] = checked_pair(previous, "full-nov-", *EARLIER_CASES["nov"], 600)
    return verdict(scores, boards, clean, november, schedule)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("games", "earlier", "source", "schedule"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    result_data = read_games(args.games, args.earlier, args.schedule)
    result = HERE / "results.json"
    if args.write:
        result.write_text(json.dumps(result_data, indent=2) + "\n")
    else:
        assert result_data == read(result)
    print(json.dumps(dict(delta=result_data["outcome_differences"], conditions=result_data["conditions"]), indent=2))
