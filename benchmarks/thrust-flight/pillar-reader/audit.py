"""Compare two aircraft readers with an independent fuselage witness on the same JPEGs."""

from argparse import ArgumentParser
from collections import Counter
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from referee import read_scene

ROLES = ("released", "trial")
EXAMPLES = {"B": 204, "C": 372, "D": 372}


def reader(source, role):
    name = "pillar_reader_" + role
    spec = spec_from_file_location(name, source / "thrust_flight.py")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module.flight_view


def measure(folder, sources):
    sys.path.insert(0, str(sources["released"]))
    from agent import component_boxes, game_thumbnail

    detect = {role: reader(sources[role], role) for role in ROLES}
    history = dict.fromkeys(ROLES)
    counts = {role: Counter(correct=0, wrong=0, missed=0) for role in ROLES}
    worst = dict.fromkeys(ROLES)
    packets = json.loads((folder / "pictures.json").read_bytes())
    examples = []
    unscored = 0
    for p in packets:
        jpeg = (folder / "pictures" / (p["image"] + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == p["image"]
        thumb = game_thumbnail(jpeg, 320)
        witness, _, over = read_scene(jpeg)
        # The referee reads a 400 x 300 decode. Report all positions in the
        # original 800 x 600 camera coordinates, including the reader's boxes.
        actual = [2 * v for v in witness] if witness else None
        results = {}
        for role in ROLES:
            view = detect[role](thumb, component_boxes, history[role])
            box = None
            error = None
            state = "missed"
            if view:
                l, t, r, b = view.craft
                history[role] = (l + r) / 2
                box = [2.5 * v for v in view.craft]
                if actual:
                    center = ((l + r) * 1.25, (t + b) * 1.25)
                    error = round(max(abs(a - b) for a, b in zip(center, actual)), 2)
                    state = "correct" if error <= 30 else "wrong"
            else:
                history[role] = None
            if over:
                history[role] = None
            if actual and not over:
                counts[role][state] += 1
                results[role] = {"state": state, "box": box, "error_px": error}
                if error is not None and (
                    worst[role] is None or error > worst[role]["error_px"]
                ):
                    worst[role] = {
                        "frame": p["frame"],
                        "jpeg": p["image"],
                        "error_px": error,
                    }
        if not results:
            unscored += 1
            continue
        if any(r["state"] != "correct" for r in results.values()):
            examples.append(
                dict(frame=p["frame"], jpeg=p["image"], referee=actual, **results)
            )
    assert all(sum(v.values()) + unscored == len(packets) for v in counts.values())
    return dict(
        decisions=len(packets),
        unscored=unscored,
        counts=counts,
        largest_error=worst,
        examples=examples,
    )


def archive(games, sources):
    courses = {case: measure(games / (case + "-candidate"), sources) for case in "ABCD"}
    totals = {
        role: {
            k: sum(v["counts"][role][k] for v in courses.values())
            for k in ("correct", "wrong", "missed")
        }
        for role in ROLES
    }
    regressions = sum(
        e["released"]["state"] == "correct" and e["trial"]["state"] != "correct"
        for v in courses.values()
        for e in v["examples"]
    )
    confirmed = {}
    for case, frame in EXAMPLES.items():
        row = next((r for r in courses[case]["examples"] if r["frame"] == frame), None)
        confirmed[case] = bool(
            row
            and row["released"]["state"] == "wrong"
            and row["trial"]["state"] == "correct"
        )
    return dict(
        courses=courses,
        totals=totals,
        newly_wrong_or_missing=regressions,
        registered_examples=confirmed,
        qualifies=all(confirmed.values())
        and regressions == 0
        and totals["trial"]["wrong"] < totals["released"]["wrong"],
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("games", "released", "trial", "output"):
        cli.add_argument(name, type=lambda v: Path(v).resolve())
    args = cli.parse_args()
    result = archive(args.games, {k: getattr(args, k) for k in ROLES})
    args.output.write_text(json.dumps(result, indent=2) + "\n")
    print(result["totals"], result["registered_examples"], result["qualifies"])
