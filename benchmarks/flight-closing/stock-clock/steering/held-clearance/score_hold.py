"""Replay each frozen player and read the final results from the original game pictures."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import audit_arm, photo, read, steering, turns
from fixed import load_player
from ship_returns import acknowledged

sys.path.insert(0, str(HERE.parent / "before-loss"))
from audit import choice, first_loss

NAMES = ("released", "clearance", "held")


def replay(root, game, recorded):
    identity = read(root / "identity.json")
    models = {name: load_player(root, name, identity) for name in NAMES}
    rows = turns(game)
    holds = []
    prior = None
    previous_reversal = None
    reversals = 0
    for row in rows:
        jpeg = photo(game / "decision-pictures", row["image_sha256"])
        recent = prior is not None and 0.15 <= row["seconds"] - prior["seconds"] <= 0.25
        options = {
            name: model.choose(jpeg, {"game_id": "asteroid_capitalist"}, consecutive=recent)
            for name, model in models.items()
        }
        assert len({(item.reason, item.point) for item in options.values()}) == 1
        assert len({(m.corner, m.last_ship, m.missing) for m in models.values()}) == 1
        normal = options["clearance"].keys
        assert options["held"].keys == normal
        frame = row["frame"]
        held = models["held"].held_flight_keys(normal, frame, row["grid_frames"], row["previous"])
        eligible = (
            previous_reversal is not None
            and recent
            and frame - prior["frame"] == row["grid_frames"]
            and models["held"].missing == 0
            and models["held"].turn_cooldown == 1
            and prior["tool"] == "sequence"
            and acknowledged(prior, row)
            and row["previous"].get("frame") == frame
        )
        assert held == (previous_reversal if eligible else normal)
        delivered = held if recorded == "held" else options[recorded].keys
        assert sorted(delivered) == steering(row)
        if eligible:
            holds.append(
                {
                    "frame": frame,
                    "seconds": row["seconds"],
                    "prior_frame": prior["frame"],
                    "accepted_frame": row["previous"]["run_frame"],
                    "jpeg": row["image_sha256"],
                    "ship": list(models["held"].last_ship),
                    "prior_reversal": list(previous_reversal),
                    "ordinary": list(normal),
                    "held": list(held),
                    "changed": held != normal,
                }
            )
        previous_reversal = normal if normal != options["released"].keys else None
        reversals += int(previous_reversal is not None)
        prior = row
    return {
        "decisions": len(rows),
        "reversals": reversals,
        "eligible_holds": len(holds),
        "changed_holds": sum(h["changed"] for h in holds),
        "holds": holds,
    }


def common_prefix(a, b):
    assert [r["frame"] for r in a] == [r["frame"] for r in b]
    idx = next((i for i, (x, y) in enumerate(zip(a, b)) if choice(x) != choice(y)), None)
    changed_image = next((x["frame"] for x, y in zip(a, b) if x["image_sha256"] != y["image_sha256"]), None)
    if idx is None:
        return None
    x, y = a[idx], b[idx]
    return {
        "frame": x["frame"],
        "seconds": x["seconds"],
        "jpeg": x["image_sha256"],
        "matching_earlier_controls": idx,
        "matching_camera_through_turn": all(
            l["image_sha256"] == r["image_sha256"] for l, r in zip(a[: idx + 1], b[: idx + 1])
        ),
        "both_accepted": idx + 1 < len(a) and acknowledged(x, a[idx + 1]) and acknowledged(y, b[idx + 1]),
        "left": steering(x),
        "right": steering(y),
        "first_changed_picture_frame": changed_image,
    }


def arm_result(root, course, name, identity):
    folder = root / f"fresh-{course}-{name}"
    r = audit_arm(folder, identity, name, "held-clearance-" + course)
    rows = turns(folder)
    loss = first_loss(rows)
    started = next((i for i, row in enumerate(rows) if type(row.get("ships")) is int), None)
    survived = started is not None and all(
        row.get("ships") == 8 and not row.get("menu") for row in rows[started:]
    )
    fields = (
        "seed",
        "game_s",
        "decisions",
        "replies",
        "complete",
        "sum_across_games",
        "best_game",
        "confirmed_restarts",
        "raw",
        "submitted",
        "dropped",
        "refused",
        "action_errors",
        "agent_errors",
        "notebook",
        "agent",
    )
    return rows, {
        **{key: r[key] for key in fields},
        "end_ships": r["end"]["ships"],
        "first_loss": loss,
        "survival_s": loss["seconds"] if loss else r["game_s"] if survived else None,
        "replay": replay(root, folder, name),
    }


def course_result(root, course, identity):
    rows, arms = {}, {}
    for name in NAMES:
        rows[name], arms[name] = arm_result(root, course, name, identity)
    assert len({arm["seed"] for arm in arms.values()}) == 1
    comparisons = {
        f"{a}-{b}": common_prefix(rows[a], rows[b])
        for a, b in (("released", "held"), ("clearance", "held"), ("released", "clearance"))
    }
    first = comparisons["clearance-held"]
    proof = None
    if first is not None:

        def witness(arm):
            return next(
                (item for item in arms[arm]["replay"]["holds"] if item["frame"] == first["frame"]), None
            )

        proof = witness("held")
        if not (
            proof
            and proof == witness("clearance")
            and proof["changed"]
            and proof["jpeg"] == first["jpeg"]
            and sorted(proof["ordinary"]) == first["left"]
            and sorted(proof["held"]) == first["right"]
        ):
            proof = None
    verified = proof is not None and all(
        pair and pair["matching_camera_through_turn"] and pair["both_accepted"]
        for pair in comparisons.values()
    )
    return {
        "arms": arms,
        "comparisons": comparisons,
        "first_hold": proof,
        "verified_first_turns": bool(verified),
    }


def score(root):
    ids = read(root / "identity.json")
    courses = {c: course_result(root, c, ids) for c in ("e", "f")}
    assert courses["e"]["arms"]["held"]["seed"] != courses["f"]["arms"]["held"]["seed"]
    cash = {}
    for name in NAMES:
        vals = [c["arms"][name]["sum_across_games"] for c in courses.values()]
        cash[name] = sum(vals) if all(type(x) is int for x in vals) else None
    pairs = [(c["arms"]["released"], c["arms"]["held"]) for c in courses.values()]
    required = {
        "complete_clocks": all(a["complete"] for c in courses.values() for a in c["arms"].values()),
        "first_holds_verified": all(c["verified_first_turns"] for c in courses.values()),
        "cash_up_three_percent_over_release": None not in cash.values()
        and cash["held"] * 100 >= cash["released"] * 103,
        "cash_above_clearance": None not in cash.values() and cash["held"] > cash["clearance"],
        "no_earlier_loss": all(
            None not in (a["survival_s"], b["survival_s"]) and b["survival_s"] >= a["survival_s"]
            for a, b in pairs
        ),
        "no_extra_restart": all(b["confirmed_restarts"] <= a["confirmed_restarts"] for a, b in pairs),
    }
    return {
        "identity": ids,
        "courses": courses,
        "cash": cash,
        "criteria": required,
        "advance": all(required.values()),
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--fixed", type=Path)
    args = cli.parse_args()
    root = args.root.resolve()
    sys.path.insert(0, str(root / "released/source"))
    result = replay(root, args.fixed.resolve(), "clearance") if args.fixed else score(root)
    print(json.dumps(result, indent=2, allow_nan=False))
