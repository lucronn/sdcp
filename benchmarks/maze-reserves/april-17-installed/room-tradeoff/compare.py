"""Audit the actual practice game, its first changed input and its first subsequent room crossing."""

import argparse
import json
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BASE = run_path(str(HERE.parent / "verify.py"))
BUILD = run_path(str(HERE / "build.py"))
DATES = {"april": "2026-04-17", "june": "2026-06-19"}


def load_game(label, role):
    ids = BUILD["IDS"]
    day = DATES[label]
    directory, slot, recorded_role = HERE, day + "-" + role, role
    if label == "april" and role == "parent":
        directory, slot, recorded_role = HERE.parent, "installed-april-17", "installed"
    return BASE["checked_run"](
        directory, slot, recorded_role, ids[role], ids[role + "_agent"], day
    )


def picture_evidence(rows, files, frame):
    jpeg = files.get(f"fork-{frame}.jpg")
    if jpeg is None:
        return None
    digest = sha256(jpeg).hexdigest()
    assert digest == rows[frame]["image_sha256"]
    board, hud = BASE["PIXELS"]["read_picture"](BytesIO(jpeg))
    recorded = rows[frame]
    assert recorded["hud"] == hud
    return {
        "frame": frame,
        "jpeg_sha256": digest,
        "pictured_hud": hud,
        "full_grid_matches_logged_cells": board == recorded["maze_tiles"],
        "board_sha256": sha256(board.encode("ascii")).hexdigest(),
    }


def summarize(game):
    summary, _, _, attempts = game
    return {
        **{
            k: summary[k]
            for k in (
                "game_seconds",
                "turn_count",
                "peak",
                "controls",
                "full_and_clean",
                "missing_frames",
                "raw_score",
            )
        },
        "attempt_peaks": [a["peak"]["score"] for a in attempts],
        "restarts": sum(a["origin"] == "verified_restart" for a in attempts),
    }


def rooms_after_opening(game, frame):
    _, rows, _, attempts = game
    for attempt in attempts:
        end = (attempt["depletion"] or {}).get("frame", max(rows))
        if attempt["opening"]["frame"] <= frame <= end:
            break
    else:
        raise ValueError(f"The shared opening at frame {frame} has no recorded attempt")
    entries = {}
    for row in rows.values():
        if frame <= row["frame"] <= end:
            hud = row.get("hud") or {}
            cells = row.get("maze_tiles") or ""
            if "floor" in hud and len(cells) == 600 and cells.count("@") == 1:
                entries.setdefault(
                    hud["floor"],
                    dict(frame=row["frame"], seconds=row["seconds"], **hud),
                )
    return list(entries.values())


def compare(label):
    parent, trial = (load_game(label, role) for role in ("parent", "candidate"))
    before, after = parent[1], trial[1]
    assert parent[0]["seed"] == trial[0]["seed"]
    assert parent[0]["opening_walls_sha256"] == trial[0]["opening_walls_sha256"]
    differences = BASE["CHECK"]["PAIR"]["forks"](before, after)
    first = differences["first_changed_reply_on_shared_picture"]
    chosen = (
        picture_evidence(after, trial[2], first["frame"])
        if first and label == "april"
        else None
    )
    score_before, score_after = (g[0]["peak"]["score"] for g in (parent, trial))
    clean = all(
        g[0]["full_and_clean"] and g[0]["game_seconds"] == 600 for g in (parent, trial)
    )
    result = {
        "date": DATES[label],
        "seed": trial[0]["seed"],
        "opening_walls_sha256": trial[0]["opening_walls_sha256"],
        "parent": summarize(parent),
        "candidate": summarize(trial),
        "score_change": score_after - score_before,
        "matched_pictures_and_actions": BASE["CHECK"]["matching_turns"](before, after),
        "differences": differences,
        "gate_passed": clean
        and (
            score_after > score_before
            if label == "april"
            else score_after >= score_before
        ),
    }
    if label == "april":
        assert score_before == 352
        result.update(
            first_changed_picture=chosen,
            changed_at_registered_opening=bool(
                first
                and first["frame"] == 10184
                and differences["identical_prefix"] == 2545
                and first["parent_key"] == "ArrowRight"
                and first["trial_key"] == "ArrowUp"
            ),
            floor_eight={
                name: BASE["eighth_floor"](game[1], game[3])
                for name, game in (("parent", parent), ("candidate", trial))
            },
            rooms_after_shared_opening={
                name: rooms_after_opening(game, first["frame"])
                for name, game in (("parent", parent), ("candidate", trial))
            }
            if first
            else {},
        )
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("board", choices=DATES)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    result = compare(args.board)
    if args.check:
        assert result == BASE["read"](HERE / (args.board + ".json"))
        print(
            "Verified",
            result["candidate"]["turn_count"],
            "moves and a pictured peak of",
            result["candidate"]["peak"]["score"],
        )
    else:
        print(json.dumps(result, indent=2))
