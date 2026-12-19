"""Measure the two openings in the recorded 44-square turn and follow its real outcome."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from audit import board, contents

DIRECTIONS = ((1, 0), (0, 1), (-1, 0), (0, -1))


def neighbor(cell, direction):
    dx, dy = DIRECTIONS[direction]
    return ((cell[0] + dx) % 25, (cell[1] + dy) % 25)


def empty_region(initial, occupied):
    if initial in occupied:
        return set()
    pending, seen = [initial], {initial}
    while pending:
        cell = pending.pop()
        for direction in range(4):
            step = neighbor(cell, direction)
            if step not in seen and step not in occupied:
                pending.append(step)
                seen.add(step)
    return seen


def verify():
    source = HERE.parent / "long-games"
    contents_by_name = contents(source / "trial-wide.tar.xz")
    ids = json.loads((HERE / "protocol.json").read_bytes())
    assert json.loads(contents_by_name["served.json"])["notebook"] == ids["parent"]
    rows = {
        r["frame"]: r
        for r in map(json.loads, contents_by_name["turns.jsonl"].splitlines())
    }
    size = ids["settings"]["wide"]["viewport"]

    def state(t):
        return board(
            contents_by_name["pictures/" + rows[t]["image_sha256"] + ".jpg"], size
        )

    cue = 2244
    earlier, _ = state(cue - 4)
    cells, food = state(cue)
    (head,) = cells - earlier
    next_cells, _ = state(cue + 4)
    (committed,) = next_cells - cells
    heading = next(d for d in range(4) if neighbor(head, d) == committed)
    busy = cells | {committed}
    openings = {
        key: len(empty_region(neighbor(committed, angle), busy))
        for angle, key in enumerate(("Right", "Down", "Left", "Up"))
        if angle != (heading + 2) % 4
    }
    moved, _ = state(cue + 8)
    (turned,) = moved - next_cells
    assert rows[cue]["params"] == {"key": "ArrowRight"} and turned == neighbor(
        committed, 0
    )
    received = rows[cue + 4]["previous"]
    assert (
        received["ok"]
        and received["tool"] == "press_key"
        and received["run_frame"] == cue + 1
    )
    pair = json.loads((source / "paired.json").read_bytes())["wide"]["trial"]
    contact = next(r for r in pair["confirmed_pickups"] if r["frame"] > cue)
    reset = next(r for r in pair["collapses"] if r["frame"] > cue)
    assert (
        contact["old_food"] == list(food)
        and contact["confirmed_frame"] < reset["frame"]
    )
    return dict(
        frame=cue,
        seconds=cue / 20,
        picture=rows[cue]["image_sha256"],
        head=head,
        committed=committed,
        visible_body=len(cells),
        food=food,
        reachable_empty_cells=openings,
        actual_key=rows[cue]["params"]["key"],
        accepted_frame=received["run_frame"],
        last_pickup_seconds=contact["confirmed_frame"] / 20,
        grew_to=contact["length"],
        reset_seconds=reset["seconds"],
    )


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
