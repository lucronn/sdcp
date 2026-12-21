"""Compare the two public April 17 runs and read the route to the battery from the peak JPEG."""

import json
import sys
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
REFERENCE = (
    BENCH
    / "maze-bank-stairs/nearby-flower/exact-reader/independent/exit-reserve"
    / "short-rescue/three-move-detour"
)
CHECK = run_path(str(REFERENCE.parent / "qualification/check.py"))
PIXELS = run_path(str(BENCH / "maze-exits/maze_pixels.py"))
DATE = "2026-04-17"


def read(path):
    return json.loads(path.read_bytes())


def checked_run(folder, slot, role, notebook, agent, day=DATE):
    game = CHECK["PAIR"]["maze_run"](
        slot,
        role,
        day,
        folder=folder,
        identities={role: notebook, role + "_agent": agent},
        allow_first_floor_pair=True,
    )
    CHECK["audit_game"](game)
    attempts = CHECK["pictured_attempts"](game)
    summary, rows, files, _ = game
    for prior, current in pairwise(json.loads(files["practice.json"])["maze_attempts"]):
        restart = current["restart"]
        issued = rows[restart["issued_frame"]]
        ack = rows[restart["acknowledged_frame"]]
        assert current["origin"] == "verified_restart" and issued["key"] == "r"
        assert (
            prior["depletion"]["frame"]
            <= issued["frame"]
            < ack["frame"]
            <= current["opening"]["frame"]
        )
        assert CHECK["POINTS"]["receipt"](ack, issued)
    return summary, rows, files, attempts


def ending(rows, files, attempts, peak):
    life = next(a for a in attempts if a["peak"]["frame"] == peak["frame"])
    picture = json.loads(files["practice.json"])["practice_score"]["picture"]
    assert picture["frame"] == peak["frame"]
    board, hud = PIXELS["read_picture"](BytesIO(files[picture["image"]]))
    assert hud == {key: peak[key] for key in hud}
    rooms = {}
    for row in rows.values():
        if not life["opening"]["frame"] <= row["frame"] <= peak["frame"]:
            continue
        reading = row.get("hud") or {}
        cells = row.get("maze_tiles") or ""
        floor = reading.get("floor", 0)
        if (
            floor < hud["floor"] - 2
            or len(cells) != 600
            or cells.count("@") != 1
            or cells.count(">") != 1
        ):
            continue
        rooms.setdefault(floor, []).append(row)
    route = []
    for (_, current), (_, following) in pairwise(sorted(rooms.items())):
        first, after = current[0], following[0]
        charge = first["hud"]["battery"]
        assert first["hud"]["floor"] + 1 == after["hud"]["floor"]
        route.append(
            {
                "floor": first["hud"]["floor"],
                "first_frame": first["frame"],
                "entry_charge": charge,
                "best_exit_using_stationary_batteries": PIXELS[
                    "stationary_exit_charge"
                ](first["maze_tiles"], charge),
                "observed_charge_on_next_floor": after["hud"]["battery"],
                "food_change": after["hud"]["nutrients"] - first["hud"]["nutrients"],
            }
        )
    distances = PIXELS["walking_distances"](board)
    assert distances == PIXELS["walking_distances"](rows[peak["frame"]]["maze_tiles"])
    return {
        "peak_jpeg": picture["image"],
        "frame": peak["frame"],
        "seconds": peak["seconds"],
        "pictured_hud": hud,
        "nearest_in_steps": distances,
        "two_preceding_rooms": route,
    }


def eighth_floor(rows, attempts):
    visits = []
    for attempt in attempts:
        start = attempt["opening"]["frame"]
        end = (attempt["depletion"] or {}).get("frame", max(rows))
        on_floor = {}
        for frame, row in rows.items():
            if not start <= frame <= end:
                continue
            cells = row.get("maze_tiles") or ""
            floor = (row.get("hud") or {}).get("floor")
            if (
                floor in (8, 9)
                and len(cells) == 600
                and cells.count("@") == cells.count(">") == 1
            ):
                on_floor.setdefault(floor, row)
        if len(on_floor) < 2:
            continue
        first, next_floor = on_floor[8], on_floor[9]
        visits.append(
            {
                "attempt": attempt["ordinal"],
                "entry_frame": first["frame"],
                "next_entry_frame": next_floor["frame"],
                "entry_cells_sha256": sha256(
                    first["maze_tiles"].encode("ascii")
                ).hexdigest(),
                "first_move": first["key"],
                "entry_charge": first["hud"]["battery"],
                "next_entry_charge": next_floor["hud"]["battery"],
                "food_gained": next_floor["hud"]["nutrients"]
                - first["hud"]["nutrients"],
                "seconds_between_entries": round(
                    next_floor["seconds"] - first["seconds"], 1
                ),
            }
        )
    return visits


def measure():
    old_id = read(REFERENCE / "identity.json")
    current_id = read(BENCH / "flood-input-recovery/startup/identity.json")
    assert (
        current_id["candidate"]
        == read(BENCH / "flood-input-recovery/startup/selection.json")["selected"]
    )
    old, before, _, earlier_attempts = checked_run(
        REFERENCE,
        "three-move-detour-april-17",
        "candidate",
        old_id["candidate"],
        old_id["agent_sha256"],
    )
    now, after, files, attempts = checked_run(
        HERE,
        "installed-april-17",
        "installed",
        current_id["candidate"],
        current_id["candidate_agent"],
    )
    assert (
        old["opening_walls_sha256"] == now["opening_walls_sha256"]
        and old["seed"] == now["seed"]
    )
    assert old["peak"]["score"] == 352 and old["full_and_clean"]
    differences = CHECK["PAIR"]["forks"](before, after)
    matched = CHECK["matching_turns"](before, after)
    return {
        "practice_date": DATE,
        "notebook": current_id["candidate"],
        "reference": old_id["candidate"],
        "seed": now["seed"],
        "opening_walls_sha256": now["opening_walls_sha256"],
        "game_seconds": now["game_seconds"],
        "delivered": now["turn_count"],
        "full_and_clean": now["full_and_clean"],
        "controls": now["controls"],
        "missing_frames": now["missing_frames"],
        "official_raw_score": now["raw_score"],
        "reference_peak": old["peak"]["score"],
        "installed_peak": now["peak"]["score"],
        "reference_attempt_peaks": [a["peak"]["score"] for a in earlier_attempts],
        "attempts": attempts,
        "matched_pictures_and_actions": matched,
        "differences": differences,
        "improved": now["full_and_clean"]
        and now["peak"]["score"] > old["peak"]["score"],
        "parity": now["full_and_clean"]
        and matched == 2999
        and now["peak"]["score"] == old["peak"]["score"],
        "ending": ending(after, files, attempts, now["peak"]),
        "floor_eight_visits": eighth_floor(after, attempts),
    }


if __name__ == "__main__":
    result = measure()
    if sys.argv[1:] == ["--check"]:
        assert result == read(HERE / "results.json")
        print(
            "Verified",
            result["delivered"],
            "turns and",
            len(result["attempts"]),
            "attempts.",
        )
    else:
        print(json.dumps(result, indent=2))
