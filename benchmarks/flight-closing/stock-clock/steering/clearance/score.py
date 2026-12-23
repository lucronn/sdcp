"""Verify the two new paired games against the registered camera and game criteria."""

from argparse import ArgumentParser
from copy import deepcopy
import json
from pathlib import Path
import sys

from replay_choices import compare, read, steering, turns
from analyze import audit_arm
from ship_returns import acknowledged, analyze as ship_returns

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "before-loss"))
from audit import choice, first_loss


def without_movement(row):
    action = deepcopy(choice(row))
    for step in action["params"].get("steps", []):
        if "keys" in step:
            step["keys"] = [key for key in step["keys"] if key not in ("a", "d", "w", "s")]
    return action


def inspect_arm(root, identity, course, arm):
    folder = root / f"fresh-{course}-{arm}"
    full = audit_arm(folder, identity, arm, "closing-clearance-" + course)
    drops = [event["first"]["frame"] for event in ship_returns(folder)["events"]]
    replay = compare(root, folder, recorded=arm, losses=drops)
    rows = turns(folder)
    loss = first_loss(rows)
    active = next((i for i, row in enumerate(rows) if type(row.get("ships")) is int), len(rows))
    survived = active < len(rows) and all(
        row.get("ships") == 8 and not row.get("menu") for row in rows[active:]
    )
    fields = (
        "seed",
        "game_s",
        "complete",
        "decisions",
        "replies",
        "dropped",
        "refused",
        "action_errors",
        "agent_errors",
        "sum_across_games",
        "best_game",
        "confirmed_restarts",
        "raw",
        "submitted",
        "agent",
        "notebook",
    )
    return rows, {
        **{k: full[k] for k in fields},
        "end_ships": full["end"]["ships"],
        "first_loss": loss,
        "survived_full_clock": survived,
        "online_choices": replay,
    }


def inspect_course(root, identity, course):
    original, a = inspect_arm(root, identity, course, "released")
    changed, b = inspect_arm(root, identity, course, "clearance")
    assert a["seed"] == b["seed"]
    assert [r["frame"] for r in original] == [r["frame"] for r in changed]
    split = next(
        (i for i, (left, right) in enumerate(zip(original, changed)) if choice(left) != choice(right)), None
    )
    first_different_picture = next(
        (x["seconds"] for x, y in zip(original, changed) if x["image_sha256"] != y["image_sha256"]), None
    )
    first = None
    if split is not None:
        x, y = original[split], changed[split]
        witness = a["online_choices"]["first"]
        assert a["online_choices"]["first"] == b["online_choices"]["first"]
        prefix = all(
            old["image_sha256"] == new["image_sha256"]
            for old, new in zip(original[: split + 1], changed[: split + 1])
        )
        accepted = (
            split + 1 < len(original)
            and acknowledged(x, original[split + 1])
            and acknowledged(y, changed[split + 1])
        )
        traced = (
            witness is not None
            and witness["frame"] == x["frame"]
            and witness["picture"] == x["image_sha256"]
            and sorted(witness["original"]) == steering(x)
            and sorted(witness["changed"]) == steering(y)
        )
        first = {
            "same_pictures_through_turn": prefix,
            "matching_pictures": split + 1 if prefix else None,
            "prior_matching_controls": split,
            "both_acknowledged": accepted,
            "matches_optical_replay": traced,
            "only_movement_changed": without_movement(x) == without_movement(y),
            "turn": witness,
        }

    def time_of_loss(run):
        if run["first_loss"]:
            return run["first_loss"]["seconds"]
        return run["game_s"] if run["survived_full_clock"] else None

    old_time, new_time = (time_of_loss(run) for run in (a, b))
    eligible = bool(
        first
        and all(
            first[key]
            for key in (
                "same_pictures_through_turn",
                "both_acknowledged",
                "matches_optical_replay",
                "only_movement_changed",
            )
        )
    )
    return {
        "arms": {"released": a, "clearance": b},
        "first_control": first,
        "first_changed_picture_s": first_different_picture,
        "matched_turn": eligible,
        "no_earlier_first_loss": old_time is not None and new_time is not None and new_time >= old_time,
        "first_loss_change_s": round(new_time - old_time, 2)
        if old_time is not None and new_time is not None
        else None,
    }


def evaluate(root):
    identity = read(root / "identity.json")
    courses = {course: inspect_course(root, identity, course) for course in ("c", "d")}
    assert courses["c"]["arms"]["released"]["seed"] != courses["d"]["arms"]["released"]["seed"]
    cash = {}
    for arm in ("released", "clearance"):
        values = [c["arms"][arm]["sum_across_games"] for c in courses.values()]
        cash[arm] = sum(values) if all(type(x) is int for x in values) else None
    required = {
        "complete_clocks": all(r["complete"] for c in courses.values() for r in c["arms"].values()),
        "matched_changed_turns": all(c["matched_turn"] for c in courses.values()),
        "three_percent_more_cash": None not in cash.values()
        and 100 * cash["clearance"] >= 103 * cash["released"],
        "no_earlier_first_loss": all(c["no_earlier_first_loss"] for c in courses.values()),
        "no_extra_restarts": all(
            c["arms"]["clearance"]["confirmed_restarts"] <= c["arms"]["released"]["confirmed_restarts"]
            for c in courses.values()
        ),
    }
    return {"courses": courses, "cash": cash, "criteria": required, "advance": all(required.values())}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root / "released/source"))
    print(json.dumps(evaluate(root), indent=2, allow_nan=False))
