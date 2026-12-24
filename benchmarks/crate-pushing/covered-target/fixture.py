"""Stage a reachable warehouse position without changing movement, drawing or scoring."""
from collections import deque
from pathlib import Path
from runpy import run_path
import json

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
STAGE = run_path(str(HERE.parent / "wall-scanlines/games.py"))["stage"]
ARROWS = (("ArrowRight", 1, 0), ("ArrowDown", 0, 1),
          ("ArrowLeft", -1, 0), ("ArrowUp", 0, -1))


def target_walk(rows):
    start, = [(x, y) for y, row in enumerate(rows) for x, char in enumerate(row) if char == "@"]
    queue = deque([(start, [])])
    seen = {start}
    while queue:
        (x, y), keys = queue.popleft()
        if rows[y][x] == ".":
            return start, (x, y), keys
        for key, dx, dy in ARROWS:
            cell = x + dx, y + dy
            if (cell not in seen and 0 <= cell[1] < len(rows) and 0 <= cell[0] < len(rows[cell[1]])
                    and rows[cell[1]][cell[0]] in " ."):
                seen.add(cell)
                queue.append((cell, keys + [key]))
    raise ValueError("No target is reachable without a push")


def stage(sdk, root, index, size, *, mode="covered"):
    record = STAGE(sdk, root, index, size)
    start, target, keys = target_walk(record["map"])
    x, y = start
    tx, ty = target
    if mode == "missing":
        # Remove the target from the fixture floor before the game clones it.
        config = root / "assets/warehouse/constants.js"
        head, body = config.read_text().split("export const levelOneMap = ", 1)
        lines = body.splitlines()
        row = lines[ty+1].strip().strip("[],").split(", ")
        assert row[tx] == "VOID"
        row[tx] = "EMPTY"
        lines[ty+1] = "  [" + ", ".join(row) + "],"
        config.write_text(head + "export const levelOneMap = " + "\n".join(lines) + "\n")
    if mode in ("covered", "missing"):
        utils = root / "assets/warehouse/utils.js"
        old = "return JSON.parse(JSON.stringify(levelOneMap)) // clone deep hack"
        assert utils.read_text().count(old) == 1
        new = f"const board = JSON.parse(JSON.stringify(levelOneMap))\n    board[{y}][{x}] = EMPTY\n    board[{ty}][{tx}] = PLAYER\n    return board"
        utils.write_text(utils.read_text().replace(old, new))
    elif mode != "original":
        raise ValueError(mode)
    record.update(mode=mode, start=list(start), destination=list(target), keys=keys)
    (root / "practice-fixture.json").write_text(json.dumps(record, indent=2) + "\n")
    return record


if __name__ == "__main__":
    from argparse import ArgumentParser
    p = ArgumentParser(description=__doc__)
    p.add_argument("sdk", type=Path)
    p.add_argument("root", type=Path)
    p.add_argument("index", type=int)
    p.add_argument("width", type=int)
    p.add_argument("height", type=int)
    p.add_argument("--mode", choices=("original", "covered", "missing"), default="covered")
    a = p.parse_args()
    print(stage(a.sdk, a.root, a.index, [a.width,a.height], mode=a.mode))
