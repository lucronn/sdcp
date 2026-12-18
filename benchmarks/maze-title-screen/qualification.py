"""Apply the recorded release thresholds to the pictures, notebook runs and measured callbacks."""

import json
import re
import sys
from pathlib import Path

from check import load, report
from check_pictures import verify as check_pictures

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-stair-arrivals"))
from check_circuits import verify as check_circuit


def qualification(root):
    identity = load(root / "identity.json")
    study = report(root)
    observations, distinct = check_pictures(root)
    optics = load(root / "optics.json")
    assert len(optics["openings"]) == 3 and optics["unique_playable_jpegs"] > 1000
    assert (
        set(optics["independent_crop_removals"].values()) == {"rejected"}
        and optics["fallbacks"] == 5
    )
    suites = load(root / "suites.json")
    result = {}
    for host in ("mac", "linux"):
        host_study = study[host]
        timing = host_study["timing"]
        suite = suites[host]
        match = re.search(r"Ran (\d+) tests? in", suite["tail"])
        assert (
            match
            and int(match.group(1)) == suite["tests"]
            and suite["source"] == identity["candidate_agent"]
        )
        suite_ok = (
            suite["exit"] == 0
            and suite["tail"].strip().endswith("OK")
            and suite["tests"] > 0
        )
        games = host_study["games"]
        complete_games = all(
            p[side]["turns"] == 149 and not p[side]["missing"]
            for p in games.values()
            for side in ("selected", "candidate")
        )
        controls = all(
            p["same_moves_on_same_pictures"] == p["same_pictures"] == 149
            for p in games.values()
        )
        score = all(
            p["candidate"]["score"] >= p["selected"]["score"] for p in games.values()
        )
        circuit_file = root / "games" / (host + "-circuit.json.gz")
        circuit = (
            check_circuit(circuit_file, identity) if circuit_file.is_file() else None
        )
        result[host] = {
            "opening_at_least_half_cheaper": timing["first_cpu_reduction_pct"] >= 50.0,
            "through_first_arrow_cheaper": timing["trial"]["through_first_board_cpu_ms"]
            < timing["selected"]["through_first_board_cpu_ms"],
            "complete_games": complete_games,
            "identical_controls_and_pictures": controls,
            "maintained_scores": score,
            "tests": suite["tests"],
            "suite_ok": suite_ok,
            "circuit": circuit,
        }
    passes = all(
        all(
            v[k]
            for k in (
                "opening_at_least_half_cheaper",
                "through_first_arrow_cheaper",
                "complete_games",
                "identical_controls_and_pictures",
                "maintained_scores",
                "suite_ok",
            )
        )
        and v["circuit"]
        and v["circuit"]["clean"]
        for v in result.values()
    )
    return {
        "qualified": bool(passes),
        "notebook": identity["candidate"] if passes else identity["selected"],
        "checked_picture_observations": observations,
        "distinct_original_pictures": distinct,
        "hosts": result,
    }


if __name__ == "__main__":
    print(json.dumps(qualification(HERE), indent=2))
