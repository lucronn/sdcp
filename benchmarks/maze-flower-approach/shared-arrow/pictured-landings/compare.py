"""Compare live peaks and follow a removed wait to the next pictured move."""

import argparse
import sys
from itertools import pairwise
from pathlib import Path

from experiment import DATES, HERE, SECONDS

sys.path.insert(0, str(HERE.parent / "ten-minutes"))
from audit import ledger, read, save
from pair_choices import acknowledged


def state(row):
    board, hud = row.get("maze_tiles"), row.get("hud")
    if not board or board.count("@") != 1 or not hud:
        return None
    return (board.index("@"), hud["floor"], hud["nutrients"], hud["battery"])


def next_move(rows, frame):
    """Read the next pictured move and retain all acknowledged arrows before it."""
    origin = state(rows[frame])
    for issued in range(frame, frame + 25, 4):
        row, following = rows.get(issued), rows.get(issued + 4)
        if not row or not following or state(row) != origin or not acknowledged(row, following):
            return None
        if row["tool"] != "skip":
            break
    else:
        return None
    offsets = {"ArrowLeft": -1, "ArrowRight": 1, "ArrowUp": -30, "ArrowDown": 30}
    if origin is None or row["key"] not in offsets:
        return None
    target = origin[0] + offsets[row["key"]]
    if not 0 <= target < len(row["maze_tiles"]) or abs(target % 30 - origin[0] % 30) > 1:
        return None
    flower_seen = row["maze_tiles"][target] == "f"
    pending_arrows = [issued]
    for f in range(issued + 4, issued + 25, 4):
        seen = rows.get(f)
        if not seen or state(seen) is None or not acknowledged(rows[f - 4], seen):
            break
        player, floor, food, charge = state(seen)
        if (player, floor, food, charge) != origin:
            if floor != origin[1]:
                break
            moved = (player, food, charge) == (target, origin[2], origin[3] - 1)
            picked = (player, food, charge) == (origin[0], origin[2] + 1, min(49, origin[3] + 10))
            if moved or (flower_seen and picked):
                return {
                    "key": row["key"],
                    "issued": issued,
                    "arrows_before_picture": pending_arrows,
                    "seen": f,
                    "state": state(seen),
                    "seconds_from_landing": (f - frame) / 20,
                    "image": seen["image_sha256"],
                }
            break
        if seen["tool"] != "skip":
            if seen["key"] != row["key"]:
                break
            pending_arrows.append(f)
        flower_seen = flower_seen or seen["maze_tiles"][target] == "f"
    return None


def matched_landings(data, pairs, attempts):
    def signature(role, event):
        if not all(k in event for k in ("sent", "middle_seen", "closed")):
            return None
        frames = [event[k] for k in ("start", "sent", "middle_seen", "closed")]
        if frames != [frames[0] + n for n in (0, 4, 8, 12)]:
            return None
        pictures = [data[role][f] for f in frames]
        if not all(acknowledged(a, b) for a, b in pairwise(pictures)):
            return None
        attempt = sum(n <= frames[0] for n in attempts[role])
        return (attempt, event["first"], event["second"], *(row["image_sha256"] for row in pictures))

    matches = []
    for previous in pairs["parent"]:
        if previous.get("outcome") != "abandoned":
            continue
        key = signature("parent", previous)
        same = [x for x in pairs["trial"] if key and signature("trial", x) == key]
        item = {"parent_close": previous.get("closed"), "matched_trials": len(same)}
        if len(same) == 1:
            new = same[0]
            item.update(trial_close=new["closed"], trial_outcome=new["outcome"])
            moves = {r: next_move(data[r], e["closed"]) for r, e in (("parent", previous), ("trial", new))}
            item["following"] = moves
            a, b = moves.values()
            if a and b and (a["key"], a["state"]) == (b["key"], b["state"]):
                item["same_move_seconds_saved"] = (
                    (a["seen"] - previous["closed"]) - (b["seen"] - new["closed"])
                ) / 20
                item["identical_result_jpeg"] = a["image"] == b["image"]
        matches.append(item)
    return matches


def closing_evidence(rows, pairs, frame):
    event = next((e for e in pairs if e.get("closed") == frame and "middle_seen" in e), None)
    if event is None:
        return None
    origin = rows[event["start"]]["maze_tiles"]
    final = rows[frame]["maze_tiles"]
    if not final:
        return {"outcome": event["outcome"], "readable": False}
    static = str.maketrans("@f", "..")
    return {
        "outcome": event["outcome"],
        "target": event["end"],
        "target_still_shows_flower": final[event["end"]] == "f",
        "same_static_board": origin.translate(static) == final.translate(static),
        "middle_hud": rows[event["middle_seen"]]["hud"],
        "closing_hud": rows[frame]["hud"],
    }


def compare_day(day, runs, records):
    snapshots, rows, pairs, attempts = {}, {}, {}, {}
    for role in ("parent", "trial"):
        case = day + "-" + role
        snapshots[role] = read(records / case / "audit.json")
        pairs[role] = read(records / case / "pairs.json")
        attempts[role] = [
            a["first_observed_frame"] for a in read(runs / case / "practice.json")["maze_attempts"]
        ]
        rows[role] = {r["frame"]: r for r in ledger(runs / case)}
    a, b = snapshots.values()
    assert a["opening"] == b["opening"] and a["seed"] == b["seed"]
    assert all(s["pictured_date"] == DATES[day] for s in snapshots.values())
    eligible = all(
        s["game_s"] == SECONDS
        and s["clock_complete"]
        and s["clean_inputs"]
        and not s["replaced"]
        and s["matched_actions"] == s["delivered"]
        for s in snapshots.values()
    )
    peaks = {r: s["pictured_peak"]["score"] for r, s in snapshots.items()}
    delta = peaks["trial"] - peaks["parent"]
    common = min(peaks.values())
    reached = {
        r: next(row["seconds"] for row in turns.values() if row.get("hud") and row["hud"]["score"] >= common)
        for r, turns in rows.items()
    }
    common_frames = sorted(rows["parent"].keys() & rows["trial"].keys())
    first = None
    for f in common_frames:
        old, new = (turns[f] for turns in rows.values())
        if (old["image_sha256"], old["params"], old["tool"]) != (
            new["image_sha256"],
            new["params"],
            new["tool"],
        ):
            first = {
                "frame": f,
                "seconds": f / 20,
                "identical_picture": old["image_sha256"] == new["image_sha256"],
                "parent": old["key"] or old["tool"],
                "trial": new["key"] or new["tool"],
            }
            if first["identical_picture"]:
                first["following"] = {role: next_move(turns, f) for role, turns in rows.items()}
                first["closing_approaches"] = {
                    role: closing_evidence(rows[role], events, f) for role, events in pairs.items()
                }
            break
    return {
        "day": DATES[day],
        "eligible": eligible,
        "peaks": peaks,
        "trial_minus_parent": delta,
        "score_result": ("tie" if delta == 0 else "win" if delta > 0 else "loss")
        if eligible
        else "incomplete",
        "time_to_lower_peak": reached,
        "first_difference": first,
        "matched_landings": matched_landings(rows, pairs, attempts),
        "attempt_peaks": {
            r: [a["peak"]["score"] for a in s["attempts"] if a["peak"]] for r, s in snapshots.items()
        },
        "delivery": {
            r: {
                k: s[k]
                for k in (
                    "delivered",
                    "decision_slots",
                    "missing_frames",
                    "action_errors",
                    "refused",
                    "replaced",
                    "dropped",
                )
            }
            for r, s in snapshots.items()
        },
        "early_arrows": {r: s["early_arrows"] for r, s in snapshots.items()},
    }


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "records", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    results = {day: compare_day(day, args.runs, args.records) for day in DATES}
    save(args.output, results)
    for day, result in results.items():
        print(day, result["peaks"], result["first_difference"], result["matched_landings"])
