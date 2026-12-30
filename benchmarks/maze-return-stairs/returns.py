"""Locate a returned player in three observed positions and price the next stair."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path


KEYS = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}
STILL = str.maketrans("@f", "..")


def distance(a, b):
    return abs(a % 30 - b % 30) + abs(a // 30 - b // 30)


def read(run):
    with (run / "turns.jsonl").open() as stream:
        return [json.loads(line) for line in stream if line.endswith("\n")]


def positions(rows):
    """Five successive decision pictures span two ordinary press/wait pairs."""
    cells = [row.get("maze_tiles") for row in rows]
    if not all(cells) or len({board.translate(STILL) for board in cells}) != 1:
        return None
    if cells[0] != cells[1] or cells[2] != cells[3]:
        return None
    a, b, back = (cells[k].index("@") for k in (0, 2, 4))
    if a != back or distance(a, b) != 1:
        return None
    expected = (b-a, None, a-b, None)
    turn = rows[-1]["frame"]
    for i, (row, change) in enumerate(zip(rows, expected)):
        tool = "press_key" if change else "skip"
        if (row["tool"] != tool or KEYS.get(row["key"]) != change
                or row["frame"] != turn - 4 * (4-i)):
            return None
        receipt = rows[i+1]["previous"]
        if (receipt.get("tool") != tool or receipt.get("ok") is not True
                or receipt.get("frame") != row["frame"] + 4
                or not row["frame"] < receipt["run_frame"] <= receipt["received_frame"] <= receipt["frame"]
                or any(receipt.get(k) for k in ("dropped", "replaced", "notice", "error", "refused"))):
            return None
    end = rows[-1]["hud"]
    for i, row in enumerate(rows):
        if row["hud"] != dict(end, battery=end["battery"] + 2 - i//2):
            return None
    return a, b


def opportunities(rows, attempts):
    events = []
    starts = {a["first_observed_frame"]: a["ordinal"] for a in attempts}
    attempt = 0
    for i, row in enumerate(rows):
        # Several restart requests can precede the same next opening.
        attempt = starts.get(row["frame"], attempt)
        if i < 4 or attempt < 2 or row.get("key") not in KEYS or not row.get("maze_tiles"):
            continue
        hud = row["hud"]
        if not 2 <= hud["battery"] <= 22:
            continue
        path = positions(rows[i-4:i+1])
        if not path:
            continue
        a, b = path
        board = row["maze_tiles"]
        stairs = board.index(">")
        if distance(a, stairs) != 1 or board[b] != ".":
            continue
        pickups = [index for index, tile in enumerate(board) if tile in "bf"]
        arrow = next(key for key, change in KEYS.items() if change == stairs - a)
        frame = row["frame"]
        events.append(dict(frame=frame, seconds=row["seconds"], attempt=attempt, hud=hud,
                           player=a, previous=b, stairs=stairs, stair_key=arrow, key=row["key"],
                           repeats=a+KEYS[row["key"]]==b,
                           nearest_pickup=min((distance(a, tile) for tile in pickups), default=None),
                           picture=row["image_sha256"], board_sha256=sha256(board.encode()).hexdigest()))
    return events


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    run = cli.parse_args().run
    practice = json.loads((run / "practice.json").read_bytes())
    print(json.dumps(opportunities(read(run), practice["maze_attempts"]), indent=2))
