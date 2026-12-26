"""Locate a closed detour on a shared floor and verify the diverging moves from original JPEGs."""

from argparse import ArgumentParser
from collections import Counter
from pathlib import Path
import sys

from native import TEN_MINUTES, save

sys.path.insert(0, str(TEN_MINUTES))
from audit import ledger
from camera_stream import frames

ARROWS = {"ArrowLeft", "ArrowRight", "ArrowUp", "ArrowDown"}


def floors(rows):
    starts = {}
    for i, r in enumerate(rows):
        if r.get("hud"):
            starts.setdefault(r["hud"]["floor"], i)
    result = {}
    for floor, start in starts.items():
        if floor + 1 not in starts:
            continue
        end = starts[floor + 1]
        keys = [r for r in rows[start:end] if r["key"] in ARROWS]
        if all(r.get("maze_tiles", "").count("@") == 1 for r in keys):
            result[floor] = rows[start], rows[end], keys
    return result


def moves(keys):
    return [(r["maze_tiles"].index("@"), r["key"]) for r in keys]


def locate(a, b):
    for floor in sorted(a.keys() & b.keys()):
        start, end, previous = a[floor]
        opening, finish, trial = b[floor]
        extra = len(trial) - len(previous)
        if start["image_sha256"] != opening["image_sha256"] or extra <= 0:
            continue
        old, new = moves(previous), moves(trial)
        i = next((j for j, (x, y) in enumerate(zip(old, new)) if x != y), len(old))
        if i == len(old) or new[i][0] != old[i][0] or old[i:] != new[i + extra :]:
            continue
        if previous[i]["image_sha256"] != trial[i]["image_sha256"]:
            continue
        return floor, {
            "parent": (start, end, previous, previous[i : i + 1]),
            "trial": (opening, finish, trial, trial[i : i + extra + 1]),
        }
    raise ValueError("The two first-floor sequences have no aligned closed detour")


def inspect(day, installed, kit):
    sys.path[:0] = [str(installed), str(kit)]
    from agent import dungeon_scene
    from dungeon_movement import pictured_hud

    rows = {role: ledger(day / role) for role in ("parent", "trial")}
    for log in rows.values():
        levels = [r["hud"]["floor"] for r in log if r.get("hud")]
        assert levels == sorted(levels), "This comparison needs one uninterrupted ascent"
    floor, roles = locate(*(floors(rows[r]) for r in ("parent", "trial")))
    result = {"floor": floor, "players": {}}
    for role, (start, finish, all_keys, branch) in roles.items():
        wanted = {r["frame"] for r in [start, finish, *branch]}
        evidence = {}
        for row, jpeg in frames(day / role / "decisions.zst", rows[role]):
            if row["frame"] not in wanted:
                continue
            board, _ = dungeon_scene(jpeg)
            hud = pictured_hud(jpeg)
            assert board.count("@") == board.count(">") == 1 and hud == row["hud"]
            assert board.index("@") == row["maze_tiles"].index("@")
            evidence[row["frame"]] = {
                "frame": row["frame"],
                "seconds": row["seconds"],
                "key": row["key"],
                "position": board.index("@"),
                "exit": board.index(">"),
                **hud,
                "jpeg": row["image_sha256"],
            }
        assert evidence.keys() == wanted
        per_frame = {r["frame"]: r for r in rows[role]}
        for r in branch:
            ack = per_frame[r["frame"] + 4]["previous"]
            assert (
                ack["tool"] == "press_key"
                and ack["ok"]
                and not any(ack.get(k) for k in ("dropped", "replaced", "error"))
            )
        result["players"][role] = {
            "arrival": evidence[start["frame"]],
            "next_floor": evidence[finish["frame"]],
            "keys_on_floor": len(all_keys),
            "branch": [evidence[r["frame"]] for r in branch],
        }
    a, b = (result["players"][r]["branch"] for r in ("parent", "trial"))
    assert a[0]["jpeg"] == b[0]["jpeg"]
    assert a[0]["position"] == b[-1]["position"] and a[0]["key"] == b[-1]["key"]
    assert len(Counter(r["nutrients"] for r in b)) == 1
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("day", "installed", "kit", "output"):
        cli.add_argument(key, type=Path)
    args = cli.parse_args()
    save(args.output, inspect(args.day, args.installed.resolve(), args.kit.resolve()))
