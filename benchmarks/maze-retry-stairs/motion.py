"""Check pictured flower positions across each regular, acknowledged paid move."""

from collections import Counter
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-flower-response"))
from survey import ARROWS, accepted, distance, flowers


def targets(before, after):
    choices = {
        cell: [new for new in after if distance(cell, new) <= 1] for cell in before
    }

    def visit(index, used, assignment):
        if index == len(before):
            yield tuple(assignment)
            return
        for dest in choices[before[index]]:
            if dest not in used:
                yield from visit(index + 1, used | {dest}, [*assignment, dest])

    return list(visit(0, set(), []))


def study(folder):
    with gzip.open(folder / "run.json.gz") as stream:
        game = json.load(stream)
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert game["served"] == game["practice"]["notebook_sha256"] == ids["selected"]
    rows = {r["frame"]: r for r in game["turns"]}
    counts = Counter()
    destinations = Counter()
    unmatched = []
    for frame, row in rows.items():
        hold, after = rows.get(frame + 4), rows.get(frame + 8)
        if (
            not hold
            or not after
            or hold["tool"] != "skip"
            or not accepted(hold, row)
            or not accepted(after, hold)
        ):
            continue
        board, observed = row.get("maze_tiles"), after.get("maze_tiles")
        first, last = row.get("hud"), after.get("hud")
        key = row["params"].get("key")
        if (
            not board
            or not observed
            or not first
            or not last
            or row["tool"] != "press_key"
            or key not in ARROWS
            or hold.get("maze_tiles") != board
            or hold.get("hud") != first
            or (first["floor"], first["nutrients"])
            != (last["floor"], last["nutrients"])
        ):
            continue
        player = board.index("@")
        attempted = player + ARROWS[key]
        if (
            not 0 <= attempted < len(board)
            or distance(attempted, player) != 1
            or board[attempted] not in "#.b"
        ):
            continue
        expected = player if board[attempted] == "#" else attempted
        if observed.index("@") != expected or last["battery"] != min(
            49, first["battery"] + (5 if board[attempted] == "b" else -1)
        ):
            continue
        old, new = flowers(board), flowers(observed)
        if not old and not new:
            continue
        counts["paid_moves_with_flowers"] += 1
        if len(old) != len(new):
            counts["changed_flower_count"] += 1
            continue
        counts["same_flower_count"] += 1
        if len(old) > 6:
            counts["too_many_for_complete_assignment"] += 1
            continue
        matches = targets(old, new)
        if not matches:
            unmatched.append(frame)
            continue
        counts["complete_assignment_within_one_tile"] += 1
        for i, cell in enumerate(old):
            observed_cells = {m[i] for m in matches}
            if len(observed_cells) != 1:
                counts["ambiguous_flowers"] += 1
                continue
            landing = observed_cells.pop()
            counts["individually_resolved_flowers"] += 1
            neighbors = [
                cell + delta
                for delta in ARROWS.values()
                if 0 <= cell + delta < len(board) and distance(cell, cell + delta) == 1
            ]
            counts["beside_battery"] += int(any(board[n] == "b" for n in neighbors))
            destinations[board[landing]] += 1
    return dict(
        counts=dict(counts), landed_on=dict(destinations), unmatched_frames=unmatched
    )


if __name__ == "__main__":
    root = HERE.parent
    inputs = {
        "april": root / "maze-next-floor/april-control-repeat",
        "september": root / "maze-next-floor/september-control-repeat",
        "july": root / "maze-flower-response/july-control",
    }
    print(json.dumps({day: study(folder) for day, folder in inputs.items()}, indent=2))
