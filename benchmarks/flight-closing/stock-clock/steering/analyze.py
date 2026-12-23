"""Verify the registered flight comparison from the four original organizer recordings."""

from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from balances import evaluate, photo, read
from ship_returns import acknowledged, steering
from trial import RELEASED, SALT


def turns(game):
    return [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]


def finish(game):
    from practice_hud import pictured_panel, read_panel

    pictures = []
    for seconds, key in read(game / "last-pair.json"):
        hud = read_panel(pictured_panel(photo(game / "decision-pictures", key)))
        pictures.append({"seconds": seconds, "sha256": key, "ships": hud.get("ships"), "cash": hud.get("cash")})
    same = (len(pictures) == 2 and type(pictures[0]["ships"]) is int and
            pictures[0]["ships"] == pictures[1]["ships"] and
            round(pictures[1]["seconds"] - pictures[0]["seconds"], 4) == .05)
    return {"ships": pictures[0]["ships"] if same else None, "pictures": pictures}


def audit_arm(game, identity, name, fresh_salt=SALT):
    record = evaluate(game)
    assert record["notebook"] == identity[name]["notebook"] and record["agent"] == identity[name]["agent"]
    raw = read(game / "practice.json")
    assert raw.get("practice_seed_salt") == (fresh_salt if game.name.startswith("fresh-") else None)
    assert raw.get("practice_date") is None
    game_details, = read(game / "gga_run_details.json")["per_game_results"]
    cadence = game_details["cadence_stats"]
    record["organizer_status"] = game_details["status"]
    record["end"] = finish(game)
    record["complete"] = (
        record["game_s"] == 120 and record["wall_capped_s"] is None and game_details["status"] == "ok"
        and record["decisions"] == record["replies"] == 599 and record["decision_grid"]["unobserved_points"] == 0
        and not any(record[key] for key in ("dropped", "refused", "action_errors", "agent_errors"))
        and not any(cadence[key] for key in ("skipped", "replaced", "relaunches", "reloads"))
    )
    return record


def compare(root, course, candidate):
    from agent import game_frame, player_ship, white_pixels

    left = root / (course + "-released")
    right = root / (course + "-" + candidate)
    arms = [turns(left), turns(right)]
    by_frame = [{row["frame"]: row for row in rows} for rows in arms]
    all_frames = sorted(by_frame[0].keys() | by_frame[1].keys())
    shared = sorted(by_frame[0].keys() & by_frame[1].keys())
    different_photo = None
    different_action = None
    for frame in shared:
        a, b = (arm[frame] for arm in by_frame)
        if different_photo is None and a["image_sha256"] != b["image_sha256"]:
            different_photo = frame
        if different_action is None and (a["tool"], a["params"]) != (b["tool"], b["params"]):
            different_action = frame

    first = None
    return_to_view = None
    qualifies = False
    if different_action is not None:
        frame = different_action
        data = []
        for game, records in zip((left, right), by_frame):
            row = records[frame]
            image, _ = game_frame(photo(game / "decision-pictures", row["image_sha256"]))
            bands = image.split()
            hull = player_ship(*bands, white_pixels(*bands))
            following = records.get(frame + 4)
            data.append({"seconds": row["seconds"], "frame": frame, "jpeg": row["image_sha256"], "ships": row.get("ships"),
                         "cash": row.get("cash"), "hull": list(hull) if hull is not None else None, "movement": steering(row),
                         "tool": row["tool"], "params": row["params"],
                         "acknowledged": following is not None and acknowledged(row, following)})
        first = dict(zip(("released", candidate), data))
        prefix = list(range(4, frame + 1, 4))
        same_prefix = ([k for k in shared if k <= frame] == prefix and
                       (different_photo is None or different_photo > frame))
        qualifies = bool(same_prefix and data[0]["movement"] and not data[1]["movement"]
                         and all(row["hull"] is None and row["acknowledged"] for row in data))
        for later in shared:
            if later <= frame:
                continue
            positions = []
            for game, records in zip((left, right), by_frame):
                row = records[later]
                raw = photo(game / "decision-pictures", row["image_sha256"])
                image, _ = game_frame(raw)
                bands = image.split()
                positions.append(player_ship(*bands, white_pixels(*bands)))
            if all(position is not None for position in positions):
                return_to_view = {"seconds": later / 20, "frame": later, "released": list(positions[0]), candidate: list(positions[1])}
                break
    matching_pictures = sum(by_frame[0][f]["image_sha256"] == by_frame[1][f]["image_sha256"] for f in shared)
    matching_controls = sum((by_frame[0][f]["tool"], by_frame[0][f]["params"]) ==
                            (by_frame[1][f]["tool"], by_frame[1][f]["params"]) for f in shared)
    return {
        "first_changed_control": different_action, "first_changed_picture": different_photo,
        "both_frames": len(shared), "unshared_frames": sorted(set(all_frames) - set(shared)),
        "first_controls": first, "matched_through_changed_movement": qualifies,
        "matching_pictures": matching_pictures, "matching_controls": matching_controls,
        "next_detected_on_both": return_to_view,
    }


def audit(root, source, candidate, fresh_salt=SALT):
    sys.path.insert(0, str(source))
    identity = read(root / ("waypoint-identity.json" if candidate == "waypoint" else "identity.json"))
    assert identity["released"]["notebook"] == RELEASED
    names = ("released", candidate)
    pairs = {course: compare(root, course, candidate) for course in ("stock", "fresh")}
    runs = {course + "-" + name: audit_arm(root / (course + "-" + name), identity, name, fresh_salt) for course in pairs for name in names}
    assert all(runs[course + "-released"]["seed"] == runs[course + "-" + candidate]["seed"] for course in pairs)
    assert runs["stock-released"]["seed"] == 708411611 and runs["fresh-released"]["seed"] != runs["stock-released"]["seed"]

    def total(values):
        return sum(values) if all(type(value) is int for value in values) else None

    cash = {name: total([runs[course + "-" + name]["sum_across_games"] for course in pairs]) for name in names}
    ships = {name: total([runs[course + "-" + name]["end"]["ships"] for course in pairs]) for name in names}
    stock = {name: runs["stock-" + name]["sum_across_games"] for name in names}
    checks = {
        "complete_clocks": all(run["complete"] for run in runs.values()),
        "both_first_moves_identified": all(pair["matched_through_changed_movement"] for pair in pairs.values()),
        "cash_up_three_percent": None not in cash.values() and cash[candidate] * 100 >= cash["released"] * 103,
        "stock_cash_at_least_even": None not in stock.values() and stock[candidate] >= stock["released"],
        "combined_ships_at_least_even": None not in ships.values() and ships[candidate] >= ships["released"],
    }
    if candidate == "loss":
        checks["no_extra_restarts_on_either_course"] = all(
            runs[course + "-loss"]["confirmed_restarts"] <= runs[course + "-released"]["confirmed_restarts"] for course in pairs
        )
    return {"candidate": candidate, "identity": identity, "runs": runs, "pairs": pairs, "cash": cash, "ships": ships,
            "criteria": checks, "advance": all(checks.values())}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("practice_source", type=Path)
    cli.add_argument("--candidate", choices=("trial", "waypoint"), default="trial")
    args = cli.parse_args()
    print(json.dumps(audit(args.root.resolve(), args.practice_source.resolve(), args.candidate), indent=2, allow_nan=False))
