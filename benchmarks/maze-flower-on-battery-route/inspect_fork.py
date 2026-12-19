"""Measure the two registered game boards independently of the player's route planner."""

from collections import deque
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path

HERE = Path(__file__).resolve().parent
readers = run_path(str(HERE.parent / "maze-next-floor/compare.py"))
read_picture = readers["read_picture"]
first_moves = readers["first_moves"]
ARROWS = {"ArrowUp": -30, "ArrowDown": 30, "ArrowLeft": -1, "ArrowRight": 1}


def distances(board, start):
    steps = {start: 0}
    pending = deque([start])
    while pending:
        cell = pending.popleft()
        for delta in ARROWS.values():
            end = cell + delta
            if (
                0 <= end < len(board)
                and abs(end % 30 - cell % 30) <= 1
                and board[end] not in "#>"
                and end not in steps
            ):
                steps[end] = steps[cell] + 1
                pending.append(end)
    return steps


def board_evidence(board, hud, proposed):
    at = board.index("@")
    step = at + ARROWS[proposed]
    assert board[step] == "."
    before, after = distances(board, at), distances(board, step)
    flowers = [i for i, c in enumerate(board) if c == "f" and i in before]
    batteries = [i for i, c in enumerate(board) if c == "b" and i in before]
    shared = []
    for f in flowers:
        if after[f] + 1 != before[f]:
            continue
        onward = distances(board, f)
        for b in batteries:
            if (
                before[b] < hud["battery"]
                and b in onward
                and before[f] + onward[b] == before[b]
            ):
                shared.append(
                    dict(
                        flower=[f % 30, f // 30],
                        battery=[b % 30, b // 30],
                        steps_to_flower=before[f],
                        steps_to_battery=before[b],
                        after_step_to_flower=after[f],
                        after_step_to_battery=after[b],
                    )
                )
    return dict(
        player=[at % 30, at // 30],
        stationary_exit_by_key=first_moves(board, hud["battery"]),
        flowers_on_affordable_battery_routes=shared,
    )


def inspect():
    original = json.loads((HERE / "cases.json").read_bytes())["boards"]
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    results = {}
    for setting, entry in zip(("april", "july"), protocol["games"], strict=True):
        day = entry["date"]
        case = original[setting]
        source = HERE.parent / entry["reference"]
        reference = json.loads(gzip.decompress((source / "run.json.gz").read_bytes()))
        row = next(r for r in reference["turns"] if r["frame"] == case["frame"])
        assert row["image_sha256"] == case["picture"] and row["key"] == case["parent"]
        board, hud = row["maze_tiles"], row["hud"]
        data = board_evidence(board, hud, case["chase"])
        current = HERE / day
        game = json.loads(gzip.decompress((current / "run.json.gz").read_bytes()))
        actual = {r["frame"]: r for r in game["turns"]}.get(case["frame"])
        photo = current / "pictures" / (case["picture"] + ".jpg")
        if not photo.is_file() and setting == "july":
            photo = HERE.parent / "maze-flower-rescue/floor-49-junction.jpg"
        if photo.is_file():
            assert sha256(photo.read_bytes()).hexdigest() == case["picture"]
            independent, counters = read_picture(photo)
            assert independent == board and counters == hud
        data.update(
            reference_picture=row["image_sha256"],
            independently_reread_picture=photo.is_file(),
            actual_action=actual["key"] if actual else None,
            actual_picture=actual["image_sha256"] if actual else None,
            same_picture_as_reference=bool(
                actual and actual["image_sha256"] == case["picture"]
            ),
        )
        results[day] = data
    return results


if __name__ == "__main__":
    print(json.dumps(inspect(), indent=2))
