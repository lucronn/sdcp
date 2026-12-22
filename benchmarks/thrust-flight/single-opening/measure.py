"""Score original camera feeds and test the pre-registered conditions for the field-center trial."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compare import commands, differences
from referee import PROTOCOL as ORIGINAL, check, read_scene

PINS = json.loads((HERE / "protocol.json").read_bytes())


def read(path):
    return json.loads(path.read_bytes())


def matching(first, second):
    rows = [commands(folder) for folder in (first, second)]
    packets = [read(folder / "pictures.json") for folder in (first, second)]
    controls = sum(
        (a["frame"], a["tool"], a["params"]) == (b["frame"], b["tool"], b["params"])
        for a, b in zip(*rows, strict=True)
    )
    frames = sum(
        a == b
        for left, right in zip(*packets, strict=True)
        for a, b in zip(left["recent"], right["recent"], strict=True)
    )
    return dict(controls=controls, frames=frames)


def picture_at(folder, frame):
    packet = next(
        p
        for p in read(folder / "pictures.json")
        if p["frame"] - 4 < frame <= p["frame"]
    )
    seconds, key = packet["recent"][(frame - 1) % 4]
    assert seconds == frame / 20
    center, gates, over = read_scene(
        (folder / "pictures" / (key + ".jpg")).read_bytes()
    )
    nearest = min((g for g in gates if center and g[1] >= center[0] - 8), default=None)
    return dict(
        frame=frame,
        picture=key,
        center=[2 * v for v in center] if center else None,
        edges=[2 * v for v in nearest] if nearest else None,
        game_over=bool(over),
    )


def compare(games, prior, cases):
    previous = check(prior, "B", "lookahead", ORIGINAL["lookahead"])
    same = matching(prior / "B-lookahead", games / "B-released")
    assert previous["clean"] and previous["gates"] == 5
    courses = {}
    for case in cases:
        cfg = PINS["cases"][case]
        old, new = [
            check(games, case, role, PINS[role], course=cfg)
            for role in ("released", "trial")
        ]
        both_clean = all(
            v["clean"] and v["drawn"] == 900 and v["camera_frames"] == 896
            for v in (old, new)
        )
        assert old["seed"] == new["seed"]
        assert all(
            old["first_gate"][k] == new["first_gate"][k]
            for k in ("frame", "upper", "lower")
        )
        changed = differences(games / (case + "-released"), games / (case + "-trial"))
        if changed:
            assert changed["same_picture"], (
                "The first decision changed after inputs diverged"
            )
        passed = (
            both_clean
            and new["gates"] >= old["gates"]
            and (not new["endings"] or bool(old["endings"]))
        )
        row = dict(released=old, trial=new, first_change=changed)
        if case == "B":
            passed = (
                both_clean
                and same == {"controls": 224, "frames": 896}
                and new["gates"] >= max(6, old["gates"] + 1)
            )
            assert old["endings"]
            first_loss = min(
                e["frame"] for player in (old, new) for e in player["endings"]
            )
            row["before_first_loss"] = {
                role: picture_at(games / (case + "-" + role), first_loss - 1)
                for role in ("released", "trial")
            }
            row["before_released_loss"] = {
                role: picture_at(
                    games / (case + "-" + role), old["endings"][0]["frame"] - 1
                )
                for role in ("released", "trial")
            }
            for role, report in (("released", old), ("trial", new)):
                if report["endings"]:
                    loss = report["endings"][0]["frame"]
                    after = [
                        turn
                        for turn in commands(games / (case + "-" + role))
                        if turn["frame"] >= loss
                    ]
                    row[role + "_after_loss"] = {
                        "decisions": len(after),
                        "commands": {
                            tool: sum(t["tool"] == tool for t in after)
                            for tool in sorted({t["tool"] for t in after})
                        },
                        "space_requests": sum(
                            t["params"].get("key", "").lower() == "space"
                            or any(
                                "space" in [k.lower() for k in step.get("keys", [])]
                                for step in t["params"].get("steps", [])
                            )
                            for t in after
                        ),
                        "last_picture": report["final_picture"],
                    }
                    row[role + "_last_approach"] = picture_at(
                        games / (case + "-" + role), report["endings"][0]["frame"] - 1
                    )
        row["passed"] = bool(passed)
        courses[case] = row
    # Every pair of courses must have genuinely different photographed openings.
    layouts = {
        case: [(p["upper"], p["lower"]) for p in row["released"]["approaches"]]
        for case, row in courses.items()
    }
    distinct = all(
        any(
            abs(a - c) > 2 or abs(b - d) > 2
            for (a, b), (c, d) in zip(layouts[first], layouts[second])
        )
        for i, first in enumerate(cases)
        for second in cases[i + 1 :]
    )
    return dict(
        courses=courses,
        historical_october=same,
        different_course_openings=distinct if len(layouts) > 1 else None,
        qualifies_for_packaging=set(cases) == set(PINS["cases"])
        and distinct
        and all(v["passed"] for v in courses.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("previous_flights", type=Path)
    cli.add_argument("--cases", nargs="+", default=["B"], choices=PINS["cases"])
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    results = json.loads(
        json.dumps(compare(args.games, args.previous_flights, args.cases))
    )
    dest = HERE / "results.json"
    if args.write:
        dest.write_text(json.dumps(results, indent=2) + "\n")
    else:
        assert results == read(dest)
    for case, item in results["courses"].items():
        print(
            case,
            [
                (
                    item[role]["gates"],
                    item[role]["replies"],
                    [e["frame"] / 20 for e in item[role]["endings"]],
                )
                for role in ("released", "trial")
            ],
            item["passed"],
        )
