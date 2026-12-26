"""Apply the registered game gates to the five first comparisons."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("parent", "trial")
OFFSETS = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowUp": -30, "ArrowDown": 30}


def read(path):
    return json.loads(path.read_bytes())


def observed_fork(report):
    fork = report["first_diversion"]
    if not fork or not fork["confirmed"]:
        return False
    for role, key in (("parent", fork["proposed"]), ("trial", fork["chosen"])):
        landed = fork[role]["first_landing"]
        if not landed or landed["position"] != fork["position"] + OFFSETS[key]:
            return False
    return fork["parent"]["jpeg"] == fork["trial"]["jpeg"]


def qualify(root=HERE):
    rows = {}
    checks = {}
    fresh = []
    observed = read(root / "landings.json")
    for host in ("mac", "ubuntu"):
        study = read(HERE / ("mac-study.json" if host == "mac" else "study.json"))
        pins = {role: read(HERE / path)["notebook"] for role, path in study["pins"].items()}
        duration = study["seconds"]
        for case, (date, order) in study["days"].items():
            name = f"{host}-{case}"
            report = read(root / f"{name}.json")
            players = report["players"]
            landings = observed[name]
            sent = len(landings) == len(report["interventions"]) and all(m["accepted"] for m in landings)
            complete = (report["date"] == date and report["order"] == order
                        and report["eligible"] and report["same_opening"] and sent
                        and all(players[r]["notebook"] == pins[r]
                                and players[r]["game_s"] == duration
                                and players[r]["delivered"] == players[r]["matched_actions"] == duration * 5 - 1
                                and players[r]["clean_acknowledgments"] == duration * 5 - 2 for r in ROLES))
            checks[name + "_clock"] = complete
            early = [players[r]["peak_200"] for r in ROLES]
            full = [players[r]["pictured_peak"]["score"] for r in ROLES]
            if case == "diagnostic":
                checks[name + "_first_turn"] = observed_fork(report)
                checks[name + "_200s_gain"] = early[1] > max(972, early[0])
            if host == "ubuntu":
                checks[name + "_240s_score"] = full[1] >= full[0]
            if case in ("nov19", "nov20"):
                fresh.append(bool(landings) and complete)
            rows[name] = dict(seconds=duration, peak_200=early, peak_full=full,
                              interventions=len(landings),
                              pictured_landings=sum(bool(m["landing"] and m["landing"]["reached"]) for m in landings),
                              decisions_per_player=players["trial"]["delivered"])
    checks["fresh_intervention"] = any(fresh)
    return dict(roles=ROLES, boards=rows, checks=checks, gameplay_passed=all(checks.values()))


if __name__ == "__main__":
    print(json.dumps(qualify(), indent=2))
