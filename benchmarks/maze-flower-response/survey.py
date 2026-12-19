"""Compare the next flower positions after repeated pictured player approaches."""
from collections import Counter, defaultdict
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import ARROWS, accepted


def flowers(board):
    return [i for i, tile in enumerate(board) if tile == "f"]


def distance(a, b):
    return abs(a % 30 - b % 30) + abs(a // 30 - b // 30)


def response(rows, frame):
    group = [rows.get(frame + offset) for offset in (-8, -4, 0, 4, 8)]
    if any(not r or not r.get("maze_tiles") or not r.get("hud") for r in group):
        return None
    if not all(accepted(b, a) for a, b in zip(group, group[1:])):
        return None
    old, wait, current, hold, after = group
    approach, key = (r["params"].get("key") for r in (old, current))
    if approach not in ARROWS or key not in ARROWS or wait["tool"] != "skip" or hold["tool"] != "skip":
        return None
    before, board, observed = [r["maze_tiles"] for r in (old, current, after)]
    if (before != wait["maze_tiles"] or board != hold["maze_tiles"] or wait["hud"] != old["hud"]
            or current["hud"] != hold["hud"]):
        return None
    if len({(r["hud"]["floor"], r["hud"]["nutrients"]) for r in (old, current, after)}) != 1:
        return None
    player, origin = board.index("@"), before.index("@")
    dest = player + ARROWS[key]
    if (origin + ARROWS[approach] != player or distance(origin, player) != 1
            or observed.index("@") != dest or distance(player, dest) != 1):
        return None
    if board[dest] not in ".b":
        return None
    price = 5 if board[dest] == "b" else -1
    if after["hud"]["battery"] != min(49,current["hud"]["battery"] + price):
        return None
    local = [i for i in flowers(board) if distance(i, player) <= 3]
    if len(local) != 1 or distance(local[0], player) < 2:
        return None
    flower = local[0]
    prior = [i for i in flowers(before) if distance(i, flower) <= 1]
    following = [i for i in flowers(observed) if distance(i, flower) <= 1]
    if len(prior) != 1 or len(following) != 1:
        return None
    if any(distance(i, following[0]) <= 1 and i != flower for i in flowers(board)):
        return None
    return (old["hud"]["floor"], before, approach, board), key, flower, following[0]


def audit(path):
    with gzip.open(path) as stream:
        rows = {r["frame"]:r for r in json.load(stream)["turns"]}
    visit, floor = 0, None
    seen = defaultdict(list)
    counts = Counter()
    examples = defaultdict(list)
    for frame, row in rows.items():
        if row.get("hud") and row["hud"]["floor"] != floor:
            floor = row["hud"]["floor"]
            visit += 1
        result = response(rows, frame)
        if result is None:
            continue
        identity, key, flower, landing = result
        counts["supported_frames"] += 1
        prior = [entry for entry in seen[identity] if entry[1] != visit]
        for name, match in (("same_arrow", True), ("different_arrow", False)):
            sources = [entry for entry in prior if (key == entry[2]) == match]
            if sources:
                previous, _, previous_key, earlier_landing = sources[-1]
                counts[name + "_queries"] += 1
                counts[name + "_same_response"] += int(earlier_landing == landing)
                if len(examples[name]) < 8:
                    examples[name].append(dict(earlier=previous, later=frame, arrows=[previous_key,key],
                                               flower=flower, destinations=[earlier_landing,landing]))
        seen[identity].append((frame, visit, key, landing))
    return dict(counts=dict(counts),examples=dict(examples))


if __name__ == "__main__":
    study = HERE.parent / "maze-next-floor"
    print(json.dumps({d:audit(study / (d + "-control-repeat") / "run.json.gz")
                      for d in ("april","september")},indent=2))
