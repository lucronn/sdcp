"""Identify a four-square piece independently in the recorded organizer pictures."""

import sys
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import separated
from measure import board


def normalized(cells):
    top = min(row for row, _ in cells)
    left = min(col for _, col in cells)
    return tuple(sorted((row - top, col - left) for row, col in cells))


def clockwise(shape):
    return normalized([(col, -row) for row, col in shape])


def contiguous(cells):
    visited = set()
    queue = [next(iter(cells))]
    while queue:
        row, col = point = queue.pop()
        if point in visited:
            continue
        visited.add(point)
        queue.extend(
            p
            for p in ((row + 1, col), (row - 1, col), (row, col + 1), (row, col - 1))
            if p in cells and p not in visited
        )
    return visited == cells


class Pose(NamedTuple):
    shape: tuple
    left: int
    top: int
    pile: frozenset


def poses(files, timeline, viewport):
    @lru_cache(maxsize=None)
    def read(key):
        return board(files["pictures/" + key + ".jpg"], viewport)

    pile = None
    result = {}
    previous = None
    for frame, key in sorted(timeline.items()):
        if key == previous:
            if frame - 1 in result:
                result[frame] = result[frame - 1]
            continue
        previous = key
        cells, banner = read(key)
        if banner:
            break
        separate = separated(cells)
        if separate is not None and contiguous(cells - separate):
            pile = separate
        elif (
            pile is None
            and len(cells) == 4
            and min(r for r, _ in cells) == 0
            and contiguous(cells)
        ):
            pile = frozenset()
        if pile is None or not pile <= cells:
            continue
        piece = cells - pile
        if len(piece) == 4 and contiguous(piece):
            result[frame] = Pose(
                normalized(piece),
                min(c for _, c in piece),
                min(r for r, _ in piece),
                pile,
            )
    return result


def acknowledged(turn, following):
    receipt = following["previous"]
    run, received = receipt.get("run_frame"), receipt.get("received_frame")
    return (
        following["frame"] == turn["frame"] + turn["grid_frames"]
        and receipt.get("frame") == following["frame"]
        and receipt.get("tool") == "press_key"
        and receipt.get("ok") is True
        and not any(receipt.get(k) for k in ("error", "notice", "dropped", "replaced"))
        and type(run) is int
        and type(received) is int
        and turn["frame"] < run <= received <= following["frame"]
    )


def rotation_counts(turns, seen):
    requests = [row for row in turns.values() if row["key"] == "ArrowUp"]
    unchanged = repeated = waited = orientation_changes = 0
    for frame, now in seen.items():
        old = seen.get(frame - 1)
        if (
            old
            and old.pile == now.pile
            and old.shape != now.shape
            and clockwise(old.shape) == now.shape
        ):
            orientation_changes += 1
    for turn in requests:
        frame = turn["frame"]
        following = turns.get(frame + turn["grid_frames"])
        if not following or not acknowledged(turn, following):
            continue
        old, new = seen.get(frame), seen.get(following["frame"])
        if not old or not new or old.pile != new.pile:
            continue
        if (old.shape, old.left) != (new.shape, new.left) or new.top < old.top:
            continue
        unchanged += 1
        repeated += following["key"] == "ArrowUp"
        waited += following["tool"] == "skip"
    return dict(
        issued=len(requests),
        visible_quarter_turns=orientation_changes,
        next_pose_still_unturned=unchanged,
        repeated_at_that_pose=repeated,
        skipped_at_that_pose=waited,
    )


def sequence(turns, timeline, seen, first, last):
    rows = []
    for frame in range(first, last + 1):
        if frame not in timeline:
            continue
        pose = seen.get(frame)
        row = dict(frame=frame, picture=timeline[frame])
        if pose:
            row.update(shape=pose.shape, left=pose.left, top=pose.top)
        if frame in turns:
            turn = turns[frame]
            row.update(
                tool=turn["tool"],
                key=turn["key"],
                prior_run_frame=turn["previous"].get("run_frame"),
            )
        rows.append(row)
    return rows
