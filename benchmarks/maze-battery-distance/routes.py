"""Measure three actual battery pursuits and price both arrows independently."""

from collections import deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-reserves/current-april"))
from verify import ARROWS, accepted


def neighbors(cell):
    return [
        (key, cell + step)
        for key, step in ARROWS.items()
        if 0 <= cell + step < 600 and abs((cell + step) % 30 - cell % 30) <= 1
    ]


def best_exit(board, charge, key):
    player = board.index("@")
    stairs = board.index(">")
    start = player + ARROWS[key]
    bits = {
        cell: 1 << n
        for n, cell in enumerate(i for i, c in enumerate(board) if c == "b")
    }

    def pay(cell, used, energy):
        bit = bits.get(cell, 0)
        return (
            (used | bit, min(49, energy + 5))
            if bit and not used & bit
            else (used, energy - 1)
        )

    used, energy = pay(start, 0, charge)
    queue = deque([(start, used, energy, 1)])
    seen = set()
    best = (-1, None)
    while queue:
        cell, used, balance, length = queue.popleft()
        if cell == stairs:
            if balance > best[0] or (
                balance == best[0] and (best[1] is None or length < best[1])
            ):
                best = balance, length
            continue
        state = cell, used, balance
        if balance <= 0 or state in seen:
            continue
        seen.add(state)
        for _, nxt in neighbors(cell):
            if board[nxt] != "#":
                mask, left = pay(nxt, used, balance)
                queue.append((nxt, mask, left, length + 1))
    return list(best)


def measure(folder, runtime=None):
    with gzip.open(folder / "run.json.gz") as stream:
        turns = json.load(stream)["turns"]
    rows = {r["frame"]: r for r in turns}
    if runtime:
        sys.path.insert(0, str(runtime))
        import agent

        ids = json.loads((HERE / "identity.json").read_bytes())
        assert (
            sha256((runtime / "agent.py").read_bytes()).hexdigest()
            == ids["candidate_agent"]
        )
    results = []
    for frame, short, expected in (
        (4232, "ArrowRight", "ArrowRight"),
        (4492, "ArrowUp", "ArrowDown"),
        (6760, "ArrowDown", "ArrowDown"),
    ):
        row = rows[frame]
        board = row["maze_tiles"]
        hud = row["hud"]
        ordinary = row["params"]["key"]
        next_room = next(
            r
            for r in turns
            if r["frame"] > frame
            and r.get("maze_tiles")
            and r.get("hud")
            and r["hud"]["floor"] != hud["floor"]
        )
        assert next_room["hud"]["floor"] == hud["floor"] + 1
        trail = [r for r in turns if frame <= r["frame"] <= next_room["frame"]]
        assert all(
            b["frame"] == a["frame"] + 4 and accepted(b, a)
            for a, b in zip(trail, trail[1:])
        )
        arrows = [r["params"]["key"] for r in trail[:-1] if r["tool"] == "press_key"]
        proposal = None
        if runtime:
            cells = list(board)
            p = board.index("@")
            stairs = board.index(">")
            assert agent.dungeon_direction(cells, p, stairs) == ordinary
            proposal = agent.dungeon_direction(cells, p, stairs, hud["battery"])
            assert proposal == expected
            for bad in (None, 0, 51, True):
                assert agent.dungeon_direction(cells, p, stairs, bad) == ordinary
        entry = next_room["hud"]
        results.append(
            dict(
                frame=frame,
                seconds=row["seconds"],
                floor=hud["floor"],
                charge=hud["battery"],
                ordinary=ordinary,
                direct=short,
                ordinary_exit=best_exit(board, hud["battery"], ordinary),
                direct_exit=best_exit(board, hud["battery"], short),
                actual_arrows_to_exit=len(arrows),
                actual_exit=entry["battery"],
                actual_nutrients_gained=entry["nutrients"] - hud["nutrients"],
                arrival_frame=next_room["frame"],
                opening_picture=row["image_sha256"],
                arrival_picture=next_room["image_sha256"],
                trial_fallback=proposal,
            )
        )
    return results


if __name__ == "__main__":
    folder = (
        Path(sys.argv[1]).resolve()
        if len(sys.argv) > 1
        else HERE.parent / "maze-flower-response/april"
    )
    runtime = Path(sys.argv[2]).resolve() if len(sys.argv) > 2 else None
    print(json.dumps(measure(folder, runtime), indent=2))
