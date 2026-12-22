"""Reconstruct all courses, the first changed control, pictured scores and confirmed passages."""

import argparse
import json
from pathlib import Path

from referee import HERE, PROTOCOL, check
from scoreboard import examples

ROLES = {
    "A": ("previous", "trial", "lookahead"),
    "B": ("previous", "trial", "lookahead"),
    "C": ("previous", "lookahead"),
}


def commands(folder):
    return [json.loads(s) for s in (folder / "turns.jsonl").read_bytes().splitlines()]


def differences(baseline, test):
    old = commands(baseline)
    new = commands(test)
    for a, b in zip(old, new, strict=True):
        assert a["frame"] == b["frame"]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            return {
                "frame": a["frame"],
                "same_picture": a["image_sha256"] == b["image_sha256"],
                "previous": [a["tool"], a["params"]],
                "revised": [b["tool"], b["params"]],
            }
    return None


def compare(root):
    assert examples(root) == json.loads(
        (HERE / "digits.json").read_bytes()
    )
    boards = {}
    for case, roles in ROLES.items():
        items = {}
        for role in roles:
            item = check(root, case, role, PROTOCOL[role])
            if role != "previous":
                item["first_difference"] = differences(
                    root / (case + "-previous"), root / (case + "-" + role)
                )
            items[role] = item
        assert len({i["seed"] for i in items.values()}) == 1
        boards[case] = items
    from itertools import combinations

    routes = [b["previous"]["approaches"] for b in boards.values()]
    distinct = all(
        any(
            abs(a["upper"] - b["upper"]) > 2 or abs(a["lower"] - b["lower"]) > 2
            for a, b in zip(first, second)
        )
        for first, second in combinations(routes, 2)
    )
    result = {}
    for role in ("trial", "lookahead"):
        pairs = [(b["previous"], b[role]) for b in boards.values() if role in b]
        result[role] = {
            "qualifying_courses": sum(
                old["clean"] and new["clean"] and new["gates"] >= old["gates"] + 3
                for old, new in pairs
            ),
            "courses": len(pairs),
            "distinct_first_openings": distinct,
        }
    return {"courses": boards, "selection_thresholds": result}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    value = compare(args.games)
    file = HERE / "results.json"
    if args.write:
        file.write_text(json.dumps(value, indent=2) + "\n")
    else:
        assert json.loads(file.read_bytes()) == json.loads(json.dumps(value))
    for case, items in value["courses"].items():
        print(
            case,
            {
                r: (i["clean"], i["gates"], (i["peak_score"] or {}).get("score"))
                for r, i in items.items()
            },
        )
    print(value["selection_thresholds"])
