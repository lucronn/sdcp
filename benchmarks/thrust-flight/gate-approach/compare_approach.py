"""Score the two fresh pairs and compare the photographed approach on the October course."""

from math import ceil, isfinite
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "pillar-reader"))
from score import course_report, compare_until, picture_at
from compare import commands

PINS = json.loads((HERE / "protocol.json").read_bytes())


def paired(games, case, sources, protocol):
    result = course_report(games, case, sources, protocol)
    for role, side in result["sides"].items():
        folder = games / (case + "-" + role)
        times = sorted(r["relay_ms"] for r in commands(folder))
        assert len(times) == 224 and all(isfinite(v) and v >= 0 for v in times)
        side["p95_ms"] = times[ceil(0.95 * len(times)) - 1]
    return result


def score(games, earlier, sources):
    courses = {k: paired(games, k, sources, PINS) for k in PINS["cases"]}
    same = compare_until(earlier / "B-released", games / "B-released", 896)
    b, m = courses["B"], courses["E"]
    exact = same == {"controls": 224, "frames": 896}
    course_layouts = [r["sides"]["released"]["approaches"] for r in (b, m)]
    distinct = any(
        abs(a["upper"] - z["upper"]) > 2 or abs(a["lower"] - z["lower"]) > 2
        for a, z in zip(*course_layouts)
    )
    clean = (
        exact
        and distinct
        and all(s["complete"] for c in courses.values() for s in c["sides"].values())
    )
    eligible = (
        clean
        and b["sides"]["trial"]["first_life_gates"] >= 6
        and b["gate_gain"] >= 1
        and m["gate_gain"] >= 0
        and m["no_earlier_loss"]
    )
    october = {}
    for role in ("released", "trial"):
        folder = games / ("B-" + role)
        took = commands(folder)
        october[role] = {
            "approach": [
                picture_at(folder, frame) for frame in (532, 548, 556, 600, 623)
            ],
            "keys_between_gates": [
                {k: row[k] for k in ("frame", "seconds", "tool", "params")}
                for row in took
                if 520 <= row["frame"] <= 624 and row["tool"] != "skip"
            ],
        }
    return dict(
        cases=courses,
        october=october,
        reproduced_october=same,
        distinct=distinct,
        complete=clean,
        qualifies_for_wider_games=eligible,
    )
