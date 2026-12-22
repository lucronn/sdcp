"""Read the practice game's original pictures and organizer receipts before applying the gate."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

from audit import HERE, ROLES, measure

sys.path.insert(0, str(HERE.parent / "retry-keys/qualification"))
from courses import compare_until
from compare import differences
from referee import check

sys.path.insert(0, str(HERE.parent / "single-opening"))
from measure import picture_at

PINS = json.loads((HERE / "protocol.json").read_bytes())


def course_report(games, case, sources, pins=PINS):
    sides = {}
    for role in ROLES:
        folder = games / (case + "-" + role)
        report = check(games, case, role, pins[role], course=pins["cases"][case])
        clock = json.loads((folder / "gga_run_details.json").read_bytes())[
            "per_game_results"
        ][0]["render_stats"]
        report["complete"] = (
            report["clean"]
            and report["drawn"] == 900
            and report["camera_frames"] == 896
            and report["replies"] == 224
            and clock["game_s"] == 45
            and not any(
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
        )
        report["first_life_gates"] = report["attempts_with_crossings"].get(1, 0)
        # No observed death through the last retained picture beats any earlier death.
        report["first_crash_frame"] = next(
            (v["frame"] for v in report["endings"]), None
        )
        report["last_approach"] = (
            picture_at(folder, report["first_crash_frame"] - 1)
            if report["first_crash_frame"]
            else None
        )
        report["readings"] = measure(folder, sources)
        sides[role] = report
    old, trial = (sides[k] for k in ROLES)
    assert old["seed"] == trial["seed"]
    first = differences(games / (case + "-released"), games / (case + "-trial"))
    assert first is None or first["same_picture"]
    return dict(
        sides=sides,
        first_change=first,
        control_and_camera_matches=compare_until(
            games / (case + "-released"), games / (case + "-trial"), 896
        ),
        gate_gain=trial["first_life_gates"] - old["first_life_gates"],
        no_earlier_loss=(trial["first_crash_frame"] or 897)
        >= (old["first_crash_frame"] or 897),
    )


def score(games, prior, sources, archived):
    cases = {c: course_report(games, c, sources) for c in PINS["cases"]}
    historical = compare_until(prior / "B-candidate", games / "B-released", 896)
    old_routes = [c["sides"]["released"]["approaches"] for c in cases.values()]
    distinct = any(
        abs(a["upper"] - b["upper"]) > 2 or abs(a["lower"] - b["lower"]) > 2
        for a, b in zip(*old_routes)
    )
    working = (
        historical == {"controls": 224, "frames": 896}
        and distinct
        and all(s["complete"] for c in cases.values() for s in c["sides"].values())
    )
    gain = sum(c["gate_gain"] for c in cases.values())
    eligible = (
        working
        and archived["qualifies"]
        and gain >= 1
        and all(c["gate_gain"] >= 0 and c["no_earlier_loss"] for c in cases.values())
    )
    return dict(
        cases=cases,
        archived_october_matches=historical,
        distinct_courses=distinct,
        complete=working,
        first_life_gate_gain=gain,
        eligible_for_qualification=eligible,
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for k in ("games", "prior", "released", "trial", "output"):
        cli.add_argument(k, type=lambda v: Path(v).resolve())
    args = cli.parse_args()
    result = score(
        args.games,
        args.prior,
        {k: getattr(args, k) for k in ROLES},
        json.loads((HERE / "archived-readings.json").read_bytes()),
    )
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    for case, row in result["cases"].items():
        print(
            case,
            [
                (r["first_life_gates"], r["first_crash_frame"], r["clean"])
                for r in row["sides"].values()
            ],
        )
    print(
        "Gate gain",
        result["first_life_gate_gain"],
        "qualifies",
        result["eligible_for_qualification"],
    )
