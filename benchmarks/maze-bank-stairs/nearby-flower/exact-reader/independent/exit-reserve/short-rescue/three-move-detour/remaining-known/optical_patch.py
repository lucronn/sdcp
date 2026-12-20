"""Losslessly store partial maze readings against an exact historical ledger."""
from hashlib import sha256
import gzip
import json


def compact(value):
    return json.dumps(value, separators=(",", ":"), sort_keys=True).encode()


def make_patch(ledger, readings):
    additions = {frame: (digest, scene) for frame, digest, scene in readings}
    entries = []
    full_grids = []
    previous = None
    for row in map(json.loads, ledger.splitlines()):
        frame = row["frame"]
        base = row.get("maze_tiles") or previous
        if frame in additions:
            digest, scene = additions[frame]
            assert digest == row["image_sha256"]
            cells = scene["cells"]
            entry = {"frame": frame}
            if cells != base:
                edits = [[i, char] for i, char in enumerate(cells) if char != base[i]] if base else []
                if base and len(compact({"edits": edits})) < len(compact({"cells": cells})):
                    entry["edits"] = edits
                else:
                    entry["cells"] = cells
            if scene["hud"] != row.get("hud"):
                entry["hud"] = scene["hud"]
            entries.append(entry)
            full = dict(entry)
            if "edits" in full:
                del full["edits"]
                full["cells"] = cells
            full_grids.append(full)
            previous = cells
        else:
            previous = (row.get("maze_scene") or {}).get("cells", base)
    assert len(entries) == len(readings)
    header = dict(version=1, ledger_sha256=sha256(ledger).hexdigest(),
                  readings_sha256=sha256(compact(readings)).hexdigest())
    # Runs of full grids can compress better than separate edit lists.
    alternatives = [compact(dict(header, frames=frames)) + b"\n" for frames in (full_grids, entries)]
    return min(alternatives, key=lambda data: len(gzip.compress(data, mtime=0)))


def restore(ledger, encoded):
    patch = json.loads(encoded)
    if patch["version"] != 1 or patch["ledger_sha256"] != sha256(ledger).hexdigest():
        raise ValueError("Optical patch belongs to a different ledger or format")
    entries = {e["frame"]: e for e in patch["frames"]}
    if list(entries) != sorted(entries) or len(entries) != len(patch["frames"]):
        raise ValueError("Invalid patch frame order")
    rows = list(map(json.loads, ledger.splitlines()))
    previous = None
    restored = []
    for row in rows:
        frame = row["frame"]
        base = row.get("maze_tiles") or previous
        entry = entries.get(frame)
        if entry is None:
            previous = (row.get("maze_scene") or {}).get("cells", base)
            continue
        complete = row.get("maze_tiles") is not None and row.get("hud") is not None
        if frame <= 240 or row.get("maze_scene") is not None or complete:
            raise ValueError("A patch may only supply missing readings after the opening")
        cells = entry.get("cells", base)
        if "edits" in entry:
            if not cells or "cells" in entry:
                raise ValueError("Tile edits need a previously observed grid")
            grid = list(cells)
            for index, value in entry["edits"]:
                if not 0 <= index < len(grid) or not isinstance(value, str) or len(value) != 1:
                    raise ValueError("Invalid tile edit")
                grid[index] = value
            cells = "".join(grid)
        hud = entry.get("hud", row.get("hud"))
        if not isinstance(cells, str) or len(cells) != 600 or not isinstance(hud, dict):
            raise ValueError("Incomplete reconstructed grid or counters")
        scene = {"cells": cells, "hud": hud}
        restored.append([frame, row["image_sha256"], scene])
        row["maze_scene"] = scene
        previous = cells
    if len(restored) != len(entries) or sha256(compact(restored)).hexdigest() != patch["readings_sha256"]:
        raise ValueError("Decoded readings disagree with the recorded observations")
    return rows
