"""Check a briefly hidden landing and follow the entering bar from the camera."""
from collections import Counter
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "early-reveal"))
from visibility import acknowledged, contiguous, recording, same_color

__all__ = ["recording", "witness", "comparison"]


def press(camera, frame, keys):
    """Match a single press to its receipt, held key and scheduled release."""
    index = frame // 4 - 1
    turn, following = camera.turns[index:index + 2]
    key = turn["key"]
    if (key not in keys or (turn["tool"], turn["params"]) != ("press_key", {"key": key})
            or not acknowledged(turn, following)):
        raise ValueError(f"Missing accepted press at {frame}")
    packet = camera.packets[index + 1]
    held = packet["held"]
    active, released = packet["program"]
    if (held["keys"] != [key] or active["keys"] != [key] or released["keys"]
            or any(s["buttons"] for s in (held, active, released))
            or active["start_frame"] != frame + 4
            or active["end_frame"] != frame + 6 or released["start_frame"] != frame + 6
            or released["end_frame"] <= frame + 6):
        raise ValueError(f"Unexpected key schedule after {frame}")
    return key


def matches(pile, board):
    return pile.keys() <= board.keys() and all(same_color([color, board[p]]) for p, color in pile.items())


def witness(camera, frame):
    """Check evidence available at the decision after the first horizontal press."""
    if not __debug__:
        raise RuntimeError("Enable camera geometry assertions")
    if type(frame) is not int or frame % 4 or not 12 <= frame <= len(camera.timeline):
        raise ValueError("Expected a decision with two preceding packets")
    press(camera, frame - 8, ("ArrowDown",))
    direction = press(camera, frame - 4, ("ArrowLeft", "ArrowRight"))
    if any(camera.timeline[t] != camera.timeline[frame] for t in range(frame - 3, frame)):
        raise ValueError("The bar was not steady for four pictures")

    before = camera.board_at(frame - 8)
    landed = camera.board_at(frame - 5)
    entry = camera.board_at(frame - 4)
    restored = camera.board_at(frame)
    old = {p: rgb for p, rgb in entry.items() if p[0] != 0}
    moving = before.keys() - old.keys()
    added = landed.keys() - old.keys()
    if (not matches(old, before) or not matches(old, landed)
            or len(moving) != 4 or not contiguous(moving)
            or added != {(r + 1, c) for r, c in moving}
            or not same_color([before[p] for p in moving] + [landed[p] for p in added])
            or not any(r == 19 or (r + 1, c) in old for r, c in added)):
        raise ValueError("Missing supported one-row descent over the old pile")
    if min(r for r, _ in landed) < 3 or 10 in Counter(r for r, _ in landed).values():
        raise ValueError("No empty row below the bar or a completed row at the landing")
    top = entry.keys() - old.keys()
    lower = {(1, c) for _, c in top}
    if (len(top) != 4 or not contiguous(top) or not matches(landed, restored)
            or restored.keys() - landed.keys() != lower
            or not same_color([entry[p] for p in top] + [restored[p] for p in lower])):
        raise ValueError("Expected the same horizontal bar one row lower over the restored pile")
    turn = camera.turns[frame // 4 - 1]
    return dict(frame=frame, direction=direction, action=turn["key"] or turn["tool"],
                landing=[list(p) for p in sorted(added)], pile_cells=len(landed),
                bar_columns=sorted(c for _, c in top), landing_picture=camera.timeline[frame - 5],
                entry_picture=camera.timeline[frame - 4], restored_picture=camera.timeline[frame])


def bar_row(board, pile, columns, color):
    moving = board.keys() - pile.keys()
    if (not matches(pile, board) or sorted(c for _, c in moving) != columns
            or len({r for r, _ in moving}) != 1
            or not same_color([color] + [board[p] for p in moving])):
        raise ValueError("Changed pile, bar color or columns")
    return next(iter(moving))[0]


def bar_clear(camera, frame, pile, columns, color):
    """Track this bar down its four columns until the shifted remainder appears."""
    bottom = min((r for r, c in pile if c in columns), default=20) - 1
    if sum(r == bottom for r, _ in pile) != 6:
        raise ValueError("The bar cannot fill a row in these columns")
    remainder = {(r + (r < bottom), c): rgb for (r, c), rgb in pile.items() if r != bottom}
    row, placed = 1, None
    for tick in range(frame + 9, len(camera.timeline) + 1):
        if camera.timeline[tick] == camera.timeline[tick - 1]:
            continue
        board = camera.board_at(tick)
        if placed:
            new = board.keys() - remainder.keys()
            if matches(remainder, board) and len(new) <= 4 and all(r < 4 for r, _ in new):
                return dict(verified=True, frame=tick, rows=[bottom], piece_frame=placed,
                            landing=[[bottom, c] for c in columns], piece_picture=camera.timeline[placed],
                            before=camera.timeline[tick - 1], after=camera.timeline[tick])
            if (camera.timeline[tick - 1] == camera.timeline[placed]
                    and board.keys() == pile.keys() and matches(pile, board)):
                continue
        current = bar_row(board, pile, columns, color)
        if not row <= current <= min(row + 2, bottom):
            raise ValueError(f"Lost the descending bar at {tick}")
        row = current
        if row == bottom:
            placed = tick
    raise ValueError("No visible row clear by this bar")


def comparison(left, right, frame):
    """Measure board U. Retain failed comparisons alongside the two game results."""
    result = dict(frame=frame, passed=False, reason=None, first_shift=None, second_receipt=None,
                  second_shift=None, clear=None, clear_frame=None, rows=[])
    boundary = min(frame + 4, len(left.timeline), len(right.timeline))
    result["identical_pictures_through"] = next(
        (t - 1 for t in range(1, boundary + 1) if left.timeline[t] != right.timeline[t]), boundary)
    index = frame // 4 - 1
    for role, camera in (("selected", left), ("trial", right)):
        waits = 0
        for turn in camera.turns[index:]:
            if turn["tool"] != "skip":
                break
            waits += 1
        result[role + "_waits"] = waits
        result[role + "_resume"] = frame + 4 * waits if index + waits < len(camera.turns) else None
    try:
        if left.seed != right.seed or result["identical_pictures_through"] != frame + 4:
            raise ValueError("Different seed or pictures before the second press takes effect")
        for a, b in zip(left.turns[:index], right.turns[:index], strict=True):
            if (a["tool"], a["params"]) != (b["tool"], b["params"]):
                raise ValueError(f"Earlier command changed at {a['frame']}")
        old, new = witness(left, frame), witness(right, frame)
        if old["direction"] != "ArrowLeft" or new["direction"] != "ArrowLeft":
            raise ValueError("Expected the first Left on both cameras")
        press(right, frame, ("ArrowLeft",))
        result["second_receipt"] = frame + 4
        pile = right.board_at(frame - 5)
        columns = new["bar_columns"]
        color = right.board_at(frame)[1, columns[0]]
        for offset in (1, 2):
            tick = frame + 1 + 4 * (offset - 1)
            shifted = [c - offset for c in columns]
            for camera, expected in ((right, shifted), (left, [c - 1 for c in columns])):
                if any(camera.timeline[t] != camera.timeline[tick] for t in range(tick + 1, tick + 4)):
                    raise ValueError(f"Movement within the packet starting at {tick}")
                if bar_row(camera.board_at(tick), pile, expected, color) != 1:
                    raise ValueError(f"Unexpected bar height at {tick}")
            result["first_shift" if offset == 1 else "second_shift"] = tick
        clear = bar_clear(right, frame, pile, shifted, color)
        result.update(clear=clear, clear_frame=clear["frame"], rows=clear["rows"])
        if result["selected_waits"] != 143 or result["trial_waits"] != 0:
            raise ValueError("The recorded waits differ from the diagnostic")
        result["passed"] = True
    except (AssertionError, ValueError, KeyError, IndexError) as exc:
        result["reason"] = str(exc) or "Invalid camera geometry"
    return result
