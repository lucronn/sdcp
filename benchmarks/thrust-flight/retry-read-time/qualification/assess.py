"""Use the organizer's receipt clock, independent gate counts and complete camera sequences."""

from argparse import ArgumentParser
import json
from math import ceil, isfinite
from pathlib import Path
import sys

from package import BUILDS, HERE

FLIGHT = HERE.parents[1]
sys.path.insert(0, str(FLIGHT / "retry-keys/qualification"))
from courses import check, compare_until, read, recovery
from compare import commands

sys.path.insert(0, str(FLIGHT.parent / "crate-pushing/goal-check"))
from roster import compare_circuits, read_circuit

CASES = read(FLIGHT / "retry-keys/qualification/protocol.json")["cases"]
ROLES = ("baseline", "candidate")
COMPLETE = {"controls": 224, "frames": 896}


def p95(values):
    assert values and all(isfinite(value) and value >= 0 for value in values)
    return sorted(values)[ceil(0.95 * len(values)) - 1]


def camera(games, case, role, folder):
    evidence = check(games, case, role, BUILDS[role], folder=folder, course=CASES[case])
    clock = read(folder / "gga_run_details.json")["per_game_results"][0]["render_stats"]
    return {
        "clean": evidence["clean"]
        and clock["game_s"] == 45
        and not any(
            clock[key]
            for key in (
                "input_timeouts",
                "hangs",
                "relaunch_reasons",
                "wall_capped_s",
                "reader_lost",
                "observer_failures",
            )
        ),
        "drawn": evidence["drawn"],
        "steps": evidence["replies"],
        "photos": evidence["camera_frames"],
        "seed": evidence["seed"],
        "gates_by_flight": list(evidence["attempts_with_crossings"].values()),
        "passages": evidence["passages"],
        "endings": evidence["endings"],
    }


def flight_pairs(games, historic):
    cases = {}
    pooled = {role: [] for role in ROLES}
    wins = 0
    within_limit = True
    for case in ("A", "C", "D"):
        ref = historic / (case + "-trial")
        old, new = (games / (case + "-" + role) for role in ROLES)
        sides = {
            role: camera(games, case, role, folder)
            for role, folder in zip(ROLES, (old, new), strict=True)
        }
        first_loss = min(
            (ending["frame"] for side in sides.values() for ending in side["endings"]),
            default=896,
        )
        times = {}
        for role, folder in zip(ROLES, (old, new), strict=True):
            values = [
                row["relay_ms"]
                for row in commands(folder)
                if row["frame"] <= first_loss
            ]
            times[role] = {"replies": len(values), "p95_ms": p95(values)}
            pooled[role].extend(values)
        ratio = times["candidate"]["p95_ms"] / times["baseline"]["p95_ms"]
        wins += ratio < 1
        within_limit &= ratio <= 1.10
        same = compare_until(old, new, 896)
        versus_archive = compare_until(ref, old, 896)
        cases[case] = {
            "sides": sides,
            "matched": same,
            "released_vs_archive": versus_archive,
            "first_life": times,
            "p95_ratio": ratio,
            "through_frame": first_loss,
            "intact": same == versus_archive == COMPLETE
            and sides["baseline"] == sides["candidate"]
            and sides["candidate"]["clean"]
            and sides["candidate"]["drawn"] == 900,
        }
    combined = {
        role: {"replies": len(values), "p95_ms": p95(values)}
        for role, values in pooled.items()
    }
    reduction = 1 - combined["candidate"]["p95_ms"] / combined["baseline"]["p95_ms"]
    return {
        "courses": cases,
        "pooled": combined,
        "p95_reduction": reduction,
        "faster_courses": wins,
        "no_course_over_ten_percent_slower": within_limit,
        "speed_gate": reduction >= 0.05 and wins >= 2 and within_limit,
        "camera_gate": all(case["intact"] for case in cases.values()),
    }


def october(games, historic):
    folder = games / "B-candidate"
    ref = historic / "repeat-B"
    previous = camera(games, "B", "baseline", ref)
    current = camera(games, "B", "candidate", folder)
    same = compare_until(ref, folder, 896)
    lost = current["endings"][0]["frame"] if current["endings"] else 897
    audit = recovery(folder, current, ref, lost)
    resumed = any(
        s["reset"] and s["gates"] and s["flight_s"] >= 8 for s in audit["sessions"]
    )
    return {
        "matched": same,
        "practice": current,
        "recovery": audit,
        "qualifies": same == COMPLETE
        and current == previous
        and current["clean"]
        and current["drawn"] == 900
        and current["gates_by_flight"] == [5, 1]
        and resumed,
    }


def roster():
    baseline = FLIGHT / "retry-keys/qualification/stock"
    candidate = HERE / "stock"
    scores = compare_circuits(
        read_circuit(baseline, BUILDS["baseline"]),
        read_circuit(candidate, BUILDS["candidate"]),
    )
    clocks = {}
    for game in read(candidate / "gga_run_details.json")["per_game_results"]:
        stats = game["render_stats"]
        clocks[game["game_id"]] = (
            game["elapsed_s"] == 30
            and game["picture_stats"]["drawn"] == 600
            and not any(
                stats[k]
                for k in (
                    "input_timeouts",
                    "hangs",
                    "relaunch_reasons",
                    "wall_capped_s",
                    "reader_lost",
                    "observer_failures",
                )
            )
        )
    return {
        "games": scores,
        "clocks": clocks,
        "qualifies": all(s["qualifies"] for s in scores.values())
        and all(clocks.values()),
    }


def assess(games, historic):
    flights = flight_pairs(games, historic)
    repeat = october(games, historic)
    stock = roster()
    eligible = (
        flights["camera_gate"]
        and flights["speed_gate"]
        and repeat["qualifies"]
        and stock["qualifies"]
    )
    return {"flights": flights, "october": repeat, "stock": stock, "eligible": eligible}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("historic", type=Path)
    cli.add_argument("result", type=Path)
    args = cli.parse_args()
    report = assess(args.games, args.historic)
    args.result.write_text(json.dumps(report, indent=2) + "\n")
    print("First-life p95", report["flights"]["pooled"], "eligible", report["eligible"])
