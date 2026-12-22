"""Reconcile the nominated retry notebook with the released pilot on all four fixed courses."""

from argparse import ArgumentParser
from itertools import combinations
import json
from math import ceil
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "pictured-retry"))
from measure_retry import check, commands, compare_until, read, recovery

PINS = read(HERE / "protocol.json")


def reply_times(folder, through):
    """Summarize organizer relay latency on decision pictures through the common first life."""
    values = sorted(
        row["relay_ms"] for row in commands(folder) if row["frame"] <= through
    )

    def percentile(fraction):
        return round(values[ceil(len(values) * fraction) - 1], 2)

    return dict(
        turns=len(values),
        median_ms=percentile(0.5),
        p95_ms=percentile(0.95),
        maximum_ms=round(values[-1], 2),
    )


def courses(games):
    report = {}
    for case, config in PINS["cases"].items():
        old, new = [
            check(games, case, role, PINS[role], course=config)
            for role in ("released", "trial")
        ]
        a, b = games / (case + "-released"), games / (case + "-trial")
        same_course = old["seed"] == new["seed"]
        loss = old["endings"][0]["frame"] if old["endings"] else None
        until = loss or 896
        common = compare_until(a, b, until)
        audit = recovery(b, new, a, loss or 897)
        lives = audit["sessions"]
        clean = all(
            row["clean"] and row["drawn"] == 900 and row["camera_frames"] == 896
            for row in (old, new)
        )
        for folder in (a, b):
            clock = read(folder / "gga_run_details.json")["per_game_results"][0][
                "render_stats"
            ]
            clean &= clock["game_s"] == 45 and not any(
                clock[k]
                for k in (
                    "input_timeouts",
                    "hangs",
                    "relaunch_reasons",
                    "wall_capped_s",
                    "reader_lost",
                    "observer_failures",
                )
            )
        intact = (
            common == {"controls": until // 4, "frames": until}
            and old["endings"][:1] == new["endings"][:1]
        )
        valid = (
            all(q["over"] and q["acknowledged"] for q in audit["requests"])
            and len({v["loss_frame"] for v in lives}) == len(audit["requests"])
            and all(v["loss_frame"] for v in lives)
        )
        if not loss:
            valid &= not audit["requests"]
        opportunity = bool(loss and 45 - loss / 20 >= 12)
        resumed = any(
            v["reset"]
            and v["last_positive"]
            and v["first_positive"]
            and v["last_positive"]["score"] > v["first_positive"]["score"]
            for v in lives
        )
        condition = (
            same_course
            and clean
            and intact
            and valid
            and old["gates"] <= new["gates"]
            and (not opportunity or resumed)
        )
        if case == "B":
            condition &= any(v["flight_s"] >= 8 and v["gates"] for v in lives)
        report[case] = dict(
            released=old,
            trial=new,
            first_flight_reply_times=dict(
                released=reply_times(a, until), trial=reply_times(b, until)
            ),
            clean_clock=clean,
            through=until,
            matching=common,
            original_flight=intact,
            valid_retry=bool(valid),
            recovery_opportunity=opportunity,
            resumed=bool(resumed),
            requests=audit["requests"],
            sessions=lives,
            passed=bool(condition),
        )
    routes = [v["released"]["approaches"] for v in report.values()]
    distinct = all(
        any(
            abs(a["upper"] - b["upper"]) > 2 or abs(a["lower"] - b["lower"]) > 2
            for a, b in zip(x, y)
        )
        for x, y in combinations(routes, 2)
    )
    return dict(
        courses=report,
        distinct_layouts=distinct,
        qualifies_for_packaging=distinct and all(v["passed"] for v in report.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    data = json.loads(json.dumps(courses(args.games)))
    if args.write:
        (HERE / "results.json").write_text(json.dumps(data, indent=2) + "\n")
    else:
        assert data == read(HERE / "results.json")
    for c, v in data["courses"].items():
        print(
            c,
            v["passed"],
            v["matching"],
            v["trial"]["attempts_with_crossings"],
            flush=True,
        )
    print("Qualified for packaging", data["qualifies_for_packaging"], flush=True)
