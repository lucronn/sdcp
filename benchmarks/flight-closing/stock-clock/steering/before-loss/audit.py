"""Reconstruct both timing experiments from the four original practice recordings."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from analyze import audit_arm, turns
from balances import photo
from play import COURSES, reverse
from ship_returns import acknowledged, steering
from trial import RELEASED, RELEASED_AGENT


def choice(row):
    return {"tool": row["tool"], "params": row["params"]}


def first_loss(rows):
    for window in zip(rows, rows[1:], rows[2:], rows[3:]):
        counts = [row.get("ships") for row in window]
        if any(type(count) is not int for count in counts) or any(row.get("menu") for row in window):
            continue
        if any(b["frame"] - a["frame"] != 4 for a, b in zip(window, window[1:])):
            continue
        if counts[0] == counts[1] == counts[2] + 1 and counts[2] == counts[3]:
            return {"seconds": window[2]["seconds"], "pictures": [
                {"frame": row["frame"], "jpeg": row["image_sha256"], "ships": count}
                for row, count in zip(window, counts)
            ]}
    return None


def inspect(original, repeat, course):
    from agent import game_frame, player_ship, white_pixels

    salt, jpeg = COURSES[course]
    identity = {"released": {"notebook": RELEASED, "agent": RELEASED_AGENT}}
    games = (original, repeat)
    score = [audit_arm(game, identity, "released", salt) for game in games]
    assert score[0]["seed"] == score[1]["seed"] and all(s["complete"] for s in score)
    old, new = [turns(game) for game in games]
    assert [a["frame"] for a in old] == [a["frame"] for a in new]
    index, = [i for i, a in enumerate(old) if a["image_sha256"] == jpeg]
    intervention, = json.loads((repeat / "intervention.json").read_bytes())
    a, b = old[index], new[index]
    assert intervention["frame"] == a["frame"] and intervention["image"] == jpeg
    assert all(x["image_sha256"] == y["image_sha256"] for x, y in zip(old[:index+1], new[:index+1]))
    assert all(choice(x) == choice(y) for x, y in zip(old[:index], new[:index]))
    assert choice(a) == choice(intervention["original"])
    assert choice(b) == reverse(choice(a)) == choice(intervention["changed"])
    assert acknowledged(a, old[index + 1]) and acknowledged(b, new[index + 1])
    img, _ = game_frame(photo(original / "decision-pictures", jpeg))
    bands = img.split()
    hull = player_ship(*bands, white_pixels(*bands))
    assert hull is not None

    changed = next((x["seconds"] for x, y in zip(old, new) if x["image_sha256"] != y["image_sha256"]), None)
    losses = [first_loss(rows) for rows in (old, new)]
    assert losses[0] and abs(losses[0]["seconds"] - a["seconds"] - .4) < .00001
    for label, s, loss in zip(("released", "turn"), score, losses):
        if loss is None:
            # An unconfirmed first drop cannot establish survival through the time limit.
            rows = old if label == "released" else new
            if s["confirmed_restarts"] or not all(row.get("ships") == a["ships"] for row in rows[index:]):
                raise ValueError(f"Unresolved first drop in {course} {label}")
    actual_or_bound = losses[1]["seconds"] if losses[1] else score[1]["game_s"]
    delta = round(actual_or_bound - losses[0]["seconds"], 2)
    measures = ("seed", "game_s", "decisions", "replies", "complete", "sum_across_games", "best_game",
                "confirmed_restarts", "dropped", "refused", "action_errors", "agent_errors", "raw", "submitted")
    return {
        "intervention_s": a["seconds"], "visible_center": list(hull), "matching_pictures_through_turn": index + 1,
        "matching_earlier_controls": index, "original_keys": steering(a), "reversed_keys": steering(b),
        "first_changed_picture_s": changed, "first_loss_change_s": delta, "lower_bound": losses[1] is None,
        "delay_at_least_0.4_s": delta >= .4,
        "arms": {name: {**{k: s[k] for k in measures}, "end_ships": s["end"]["ships"], "first_loss": loss}
                 for name, s, loss in zip(("released", "turn"), score, losses)}
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("games", type=Path, help="Contains stock-released, stock-turn, fresh-released and fresh-turn")
    args = parser.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    root = args.games.resolve()
    result = {course: inspect(root / (course + "-released"), root / (course + "-turn"), course) for course in COURSES}
    assert result["stock"]["arms"]["released"]["seed"] != result["fresh"]["arms"]["released"]["seed"]
    result["registered_delay_on_both"] = all(result[c]["delay_at_least_0.4_s"] for c in COURSES)
    print(json.dumps(result, indent=2, allow_nan=False))
