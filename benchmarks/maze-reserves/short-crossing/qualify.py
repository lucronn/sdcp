"""Evaluate the registered primary clocks using the two published first-game scorecards."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("parent", "trial")


def read(path):
    return json.loads(path.read_bytes())


def primary(study_dir=HERE):
    boards = {}
    checks = {}
    for host in ("mac", "ubuntu"):
        label = host + "-diagnostic"
        report = read(study_dir / (label + ".json"))
        config = read(study_dir / ("mac-study.json" if host == "mac" else "study.json"))
        date, order = config["days"]["diagnostic"]
        seconds = config["seconds"]
        players = report["players"]
        checks[host + "_complete"] = (
            report["eligible"] and report["same_opening"] and report["date"] == date
            and report["order"] == order
            and all(
                players[r]["notebook"] == read(study_dir / config["pins"][r])["notebook"]
                and players[r]["game_s"] == seconds
                and players[r]["delivered"] == players[r]["matched_actions"] == seconds * 5 - 1
                and players[r]["clean_receipts"] == seconds * 5 - 2
                for r in ROLES
            )
        )
        outcomes = report["first_outcomes"]
        gain = report["crossing_gain"] or {}
        pickup = outcomes.get("trial", {}).get("pickup")
        checks[host + "_pickup_and_charge"] = bool(
            report["confirmed"] and pickup and gain.get("nutrients", 0) > 0 and gain.get("battery", 0) > 0
        )
        boards[label] = dict(
            seconds=seconds, matched=[players[r]["matched_actions"] for r in ROLES],
            peak=[players[r]["pictured_peak"]["score"] for r in ROLES],
            floor=[players[r]["furthest_floor"] for r in ROLES],
            crossing=[(outcomes.get(r, {}).get("next_floor") or {}).get("hud") for r in ROLES],
            first_difference=report["first_different_action"],
            pickup_seconds=pickup["seconds"] if pickup else None,
            crossing_gain=report["crossing_gain"],
        )
    ubuntu = boards["ubuntu-diagnostic"]
    checks["ubuntu_floor_five"] = ubuntu["floor"][1] >= 5
    checks["ubuntu_above_32"] = ubuntu["peak"][1] > 32
    return dict(roles=list(ROLES), boards=boards, checks=checks, primary_passed=all(checks.values()))


if __name__ == "__main__":
    print(json.dumps(primary(), indent=2))
