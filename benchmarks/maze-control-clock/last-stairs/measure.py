"""Check the two game clocks, original pictures, action logs and organizer score rows."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

import polars as pl

from trial import HERE

sys.path.insert(0, str(HERE.parent / "headless-mesa"))
from camera import read_camera, read_timeline


def read(path):
    return json.loads(path.read_bytes())


def camera_file(folder, key):
    return folder / "decision-pictures" / (key + ".jpg")


def rows_by_frame(folder):
    with (folder / "turns.jsonl").open() as stream:
        return {row["frame"]: row for row in map(json.loads, stream)}


def game(folder, source, identity, seconds, picture_scores=None):
    practice = read(folder / "practice.json")
    original, = read(folder / "gga_run_details.json")["per_game_results"]
    row, = pl.read_parquet(folder / "submission.parquet").to_dicts()
    if (practice["source_sha256"] != identity["agent"] or row != practice["gateway_row"]
            or row["score"] != original["normalized_score"]):
        raise ValueError(f"The original game and notebook receipts differ in {folder.name}")
    if picture_scores is None:
        scores = read_camera(source, folder, None, expected_notebook=identity["notebook"])
    else:
        scores = read_timeline(source, folder, None, picture_scores, expected_notebook=identity["notebook"])
    opening = practice["opening_layout"]
    rows = rows_by_frame(folder)
    if opening is not None and [rows[f]["image_sha256"] for f in opening["frames"]] != opening["images"]:
        raise ValueError("Missing original opening pictures")
    expected = list(range(4, seconds * 20, 4))
    gaps = [f for f in expected if f not in rows]
    cadence = original["cadence_stats"]
    clean = (list(rows) == expected and scores["game_s"] == seconds and original["status"] == "ok"
             and not original.get("agent_error") and practice["wall_capped_s"] is None
             and practice["agent_errors"] == practice["refused"] == practice["dropped"] ==
             original["action_errors"] == original["dropped"] == cadence["refused"] ==
             cadence["dropped"] == cadence["replaced"] == cadence["relaunches"] == cadence["reloads"] == 0
             and original["steps"] == cadence["replies"] == len(expected))
    return rows, {
        "notebook": identity["notebook"], "game_seconds": scores["game_s"], "seed": scores["seed"],
        "pictured_date": opening.get("pictured_date") if opening else None,
        "opening_images": opening["images"] if opening else [],
        "opening_walls_sha256": sha256(opening["walls"].encode()).hexdigest() if opening else None,
        "drawn_game_frames": original["picture_stats"]["drawn"], "decisions": len(rows),
        "missing_decisions": len(gaps), "first_missing_frames": gaps[:12],
        "missing_through_last_observation": sum(f <= max(rows) for f in gaps),
        "wall_capped_at_game_s": practice["wall_capped_s"],
        "accepted_replies": cadence["replies"] - cadence["refused"], "clean_delivery": clean,
        "best": scores["best_at"]["full"]["highest_confirmed"], "confirmed_pairs": scores["confirmed_pairs"],
        "score_reader_differences": scores["different_from_live_reader"], "raw_score": scores["organizer_raw_score"],
        "saved_score": row["score"], "renderer": practice["rendering"]["gl_renderer"],
    }


def move(row):
    return row["tool"], row["params"]


def decision(folder, row):
    from agent import dungeon_scene, dungeon_routes
    cells, hud = dungeon_scene(camera_file(folder, row["image_sha256"]).read_bytes())
    result = {"picture": row["image_sha256"], "tool": row["tool"], "params": row["params"], "hud": hud}
    if all(cells.count(marker) == 1 for marker in ("@", ">")):
        player, stairs = cells.index("@"), cells.index(">")
        route = dungeon_routes("".join(cells).replace("f", "#"), player).get(stairs)
        result.update(player=player, stairs=stairs, unoccupied_steps_to_stairs=route[0] if route else None)
    return result


def compare(stock, candidate, before, after, seconds, *, identities=None, picture_scores=None):
    if identities is None:
        identities = read(HERE / "identity.json")
    scores = {} if picture_scores is None else picture_scores
    old_rows, old = game(before, stock / "source", identities["release"], seconds, scores.get("release"))
    new_rows, new = game(after, candidate / "source", identities["trial"], seconds, scores.get("trial"))
    identity_fields = ("seed","pictured_date","opening_walls_sha256")
    if any(old[k] is not None and new[k] is not None and old[k] != new[k] for k in identity_fields):
        raise ValueError("The two players did not receive the same dated maze")
    witnessed_opening = all(old[k] is not None and new[k] is not None for k in identity_fields)
    frames = sorted(old_rows.keys() & new_rows.keys())
    same_pictures = [f for f in frames if old_rows[f]["image_sha256"] == new_rows[f]["image_sha256"]]
    same_moves = [f for f in frames if move(old_rows[f]) == move(new_rows[f])]
    matched = set(same_moves) & set(same_pictures)
    prefix_end = next((f for f in range(4, seconds * 20, 4) if f not in matched), None)
    first = next((f for f in frames if move(old_rows[f]) != move(new_rows[f])), None)
    prefix = range(4, (seconds - 5) * 20, 4)
    exact_prefix = set(prefix).issubset(matched)
    change = None
    if first is not None:
        change = {"frame": first, "seconds": first / 20,
                  "release": decision(before, old_rows[first]), "trial": decision(after, new_rows[first])}
        for name, rows in (("release", old_rows), ("trial", new_rows)):
            floor = (rows[first].get("hud") or {}).get("floor")
            arrival = next((r for f, r in rows.items() if f > first and floor is not None
                            and (r.get("hud") or {}).get("floor") == floor + 1), None)
            change[name]["next_floor"] = {"seconds": arrival["seconds"], "picture": arrival["image_sha256"],
                                          "hud": arrival["hud"]} if arrival else None
    difference = new["best"]["score"] - old["best"]["score"] if old["best"] and new["best"] else None
    valid = (witnessed_opening and old["clean_delivery"] and new["clean_delivery"] and exact_prefix
             and old["score_reader_differences"] == new["score_reader_differences"] == 0)
    return {"release": old, "trial": new, "shared_decisions": len(frames), "matching_pictures": len(same_pictures),
            "matching_controls": len(same_moves), "expected_prefix": len(prefix), "identical_prefix": exact_prefix,
            "first_missing_or_different_frame": prefix_end,
            "first_different_control": change, "score_difference": difference, "valid_comparison": valid}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("released_stage", "trial_stage", "released_game", "trial_game"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--seconds", required=True, type=int)
    args = cli.parse_args()
    print(json.dumps(compare(args.released_stage, args.trial_stage, args.released_game, args.trial_game,
                             args.seconds), indent=2, allow_nan=False))
