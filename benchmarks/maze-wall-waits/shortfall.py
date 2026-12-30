"""Measure the last stretch after a catch on the lowest-scoring paired board."""
from collections import deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys


def distance(cells):
    start, end = cells.index("@"), cells.index(">")
    frontier = deque([(start, 0)])
    seen = {start}
    while frontier:
        tile, steps = frontier.popleft()
        if tile == end:
            return steps
        for dest in (tile - 30, tile + 30, tile - 1, tile + 1):
            if (0 <= dest < len(cells) and abs(tile % 30 - dest % 30) <= 1
                    and cells[dest] != "#" and dest not in seen):
                seen.add(dest)
                frontier.append((dest, steps + 1))
    raise ValueError("Stairs unreachable")


def measure(root):
    selection = json.loads((root / "selection.json").read_bytes())
    i, pair = min(enumerate(selection["pairs"]), key=lambda item: item[1]["trial"])
    name = f"pair{i}-trial"
    report = (root / f"{name}.json").read_bytes()
    assert sha256(report).hexdigest() == pair["runs"][name]["report"]
    folder = root / "records" / name
    saved = (folder / "practice.json").read_bytes()
    raw = gzip.decompress((folder / "turns.jsonl.gz").read_bytes())
    for key, data in (("practice.json", saved), ("turns.jsonl", raw)):
        assert sha256(data).hexdigest() == json.loads(report)["files"][key]
    rows = list(map(json.loads, raw.splitlines()))
    failures = []
    for attempt in json.loads(saved)["maze_attempts"]:
        if not attempt["depletion"]:
            continue
        last = attempt["depletion"]
        assert last["battery"] == 0
        floor = last["floor"]
        frames = [r for r in rows if attempt["first_observed_frame"] <= r["frame"] <= last["frame"]
                  and r.get("hud") and r["hud"]["floor"] == floor]
        first, peak = frames[0], attempt["peak"]
        assert peak["floor"] == floor and peak["nutrients"] == first["hud"]["nutrients"] + 1
        caught = next(r for r in frames if r["hud"]["nutrients"] == peak["nutrients"])
        assert caught["frame"] == peak["frame"] and caught["image_sha256"] == peak["sha256"]
        charge = caught["hud"]["battery"]
        steps = distance(caught["maze_tiles"])
        failures.append(dict(attempt=attempt["ordinal"], floor=floor,
                             entry_frame=first["frame"], entry_charge=first["hud"]["battery"],
                             entry_distance=distance(first["maze_tiles"]), catch_frame=caught["frame"],
                             after_catch=charge, steps_to_stairs=steps, gap_without_pickups=steps - charge,
                             depleted_frame=last["frame"]))
    return dict(day=pair["day"], game=name, attempts=failures)


if __name__ == "__main__":
    assert __debug__ and sys.flags.isolated and sys.dont_write_bytecode
    print(json.dumps(measure(Path(sys.argv[1])), indent=2))
