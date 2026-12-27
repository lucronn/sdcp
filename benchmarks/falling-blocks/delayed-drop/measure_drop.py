"""Verify a delayed descent from organizer input logs and 20 Hz court pictures."""
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "early-reveal"))
from visibility import acknowledged, contiguous, recording, same_color
from score import DOUBLE

__all__ = ["recording", "witness", "comparison"]
SINGLE = ("press_key", {"key": "ArrowDown"})
PAIR = ("sequence", {"steps": [{"keys": [], "duration_frames": 1}, *DOUBLE]})


def check_program(packet, command):
    """Check the held keys, scheduled pulses, and explicit final release."""
    frame = packet["frame"]
    program = packet["program"]
    expected = PAIR[1]["steps"] if command == PAIR else [
        {"keys": ["ArrowDown"], "duration_frames": 2}, {"keys": [], "duration_frames": 0}
    ]
    held = packet["held"]
    if held["keys"] != expected[0]["keys"] or held["buttons"]:
        raise ValueError(f"Wrong held controls at {frame}")
    for step, requested in zip(program, expected, strict=True):
        duration = requested["duration_frames"]
        if (step["keys"] != requested["keys"] or step["buttons"] or step["start_frame"] != frame
                or step["end_frame"] <= frame or (duration and step["end_frame"] != frame + duration)):
            raise ValueError(f"Unexpected input schedule at {frame}")
        frame += duration


def controls(camera, index):
    for i in range(index - 2, min(index + 3, len(camera.turns))):
        turn, packet = camera.turns[i], camera.packets[i]
        if ((turn["fps"], turn["grid_frames"]) != (20, 4)
                or not packet["seconds"] == turn["seconds"] == turn["frame"] / 20):
            raise ValueError(f"Inconsistent clock at frame {turn['frame']}")
    down, wait, current = camera.turns[index - 2:index + 1]
    if (down["tool"], down["params"]) != SINGLE or not acknowledged(down, wait):
        raise ValueError("No accepted initial Down")
    if (wait["tool"], wait["params"]) != ("skip", {}) or not acknowledged(wait, current):
        raise ValueError("No accepted wait")
    if "down arrow moves it down faster" not in camera.packets[0]["info"]["controls"].lower():
        raise ValueError("No documented soft drop")
    for packet in (camera.packets[index - 2], camera.packets[index]):
        if any(s["keys"] or s["buttons"] for s in [packet["held"], *packet["program"]]):
            raise ValueError("Input already active at the start of a drop")
    check_program(camera.packets[index - 1], SINGLE)
    command = current["tool"], current["params"]
    if command not in (SINGLE, PAIR):
        raise ValueError("Expected a single Down or a release followed by two taps")
    if index + 1 < len(camera.turns):
        if not acknowledged(current, camera.turns[index + 1]):
            raise ValueError("Invalid drop receipt")
        check_program(camera.packets[index + 1], command)
    return command


def pose(camera, frame):
    for start, end in ((frame - 8, frame - 4), (frame - 3, frame)):
        if any(camera.timeline[t] != camera.timeline[start] for t in range(start + 1, end + 1)):
            raise ValueError(f"Pictures changed between {start} and {end}")
    old = camera.board_at(frame - 8)
    now = camera.board_at(frame)
    # Each vacated cell is the top of a vertical run of moving cells.
    # Free space below the piece separates that run from the stationary pile.
    moving = set()
    for row, col in old.keys() - now.keys():
        while (row, col) in old:
            moving.add((row, col))
            row += 1
    pile = old.keys() - moving
    piece = {(r + 1, c) for r, c in moving}
    if (len(piece) != 4 or not contiguous(piece) or now.keys() != pile | piece
            or not same_color([old[p] for p in moving] + [now[p] for p in piece])
            or any(not same_color([old[p], now[p]]) for p in pile)):
        raise ValueError("Expected the same pile and four cells exactly one row lower")
    if any(r + d >= 20 or (r + d, c) in pile for r, c in piece for d in range(1, 7)):
        raise ValueError("Insufficient clearance for a pair")
    return now, piece, pile


def displacement(seen, original, piece, pile):
    if not pile <= seen.keys() or any(not same_color([seen[p], original[p]]) for p in pile):
        raise ValueError("Pile changed")
    moving = seen.keys() - pile
    if len(moving) != 4:
        raise ValueError("Lost sight of the piece")
    drop = min(r for r, _ in moving) - min(r for r, _ in piece)
    if (moving != {(r + drop, c) for r, c in piece}
            or not same_color([original[p] for p in piece] + [seen[p] for p in moving])):
        raise ValueError("Piece changed shape, column or color")
    return drop


def witness(camera, frame):
    """Require valid prior evidence, and report any ambiguity after the command."""
    if not __debug__:
        raise RuntimeError("Enable assertions for camera geometry checks")
    if type(frame) is not int or frame % 4 or not 12 <= frame <= len(camera.timeline):
        raise ValueError("Expected a decision with two preceding packets")
    command = controls(camera, frame // 4 - 1)
    now, piece, pile = pose(camera, frame)
    top = min(r for r, _ in piece)
    start = frame + 4
    end = min(frame + 8, len(camera.timeline))
    result = dict(frame=frame, role="trial" if command == PAIR else "selected",
                  piece_row_column=[list(p) for p in sorted(piece)], pile_cells=len(pile),
                  top=top, start_top=None, receipt_frame=start if start <= end else None,
                  before_input=[], changes=[], through=frame, clock_ended=end < frame + 8,
                  verified=False, reason=None)
    # The organizer draws the receipt frame before applying the new program.
    dropped = 0
    for tick in range(frame + 1, end + 1):
        if camera.timeline[tick] != camera.timeline[tick - 1]:
            try:
                current = displacement(camera.board_at(tick), now, piece, pile)
            except (AssertionError, ValueError) as exc:
                result["reason"] = f"{str(exc) or 'Unreadable court'} at frame {tick}"
                return result
            if current != dropped:
                changes = result["before_input"] if tick <= start else result["changes"]
                changes.append([tick, current - dropped])
                dropped = current
        if tick == start:
            result["start_top"] = top + dropped
        result["through"] = tick

    expected = [[start + 2, 1], [start + 4, 1]] if command == PAIR else [[start + 1, 1]]
    if result["clock_ended"]:
        result["reason"] = "Clock ended before the four post-input pictures"
    elif [delta for _, delta in result["before_input"]] not in ([], [1]):
        result["reason"] = "Unexpected movement before the program"
    elif result["changes"] != expected:
        result["reason"] = "Motion differs from scheduled taps, possibly due to gravity"
    else:
        result["verified"] = True
    return result


def comparison(left, right, frame):
    """Compare the first changed request from two recordings of the same opening."""
    selected = witness(left, frame)
    trial = witness(right, frame)
    if left.seed != right.seed or selected["role"] != "selected" or trial["role"] != "trial":
        raise ValueError("Expected a single and a pair on the same seed")
    for i in range(frame // 4 - 1):
        a, b = left.turns[i], right.turns[i]
        if (a["tool"], a["params"]) != (b["tool"], b["params"]):
            raise ValueError(f"Earlier command changed at frame {a['frame']}")
    boundary = min(frame + 4, len(left.timeline), len(right.timeline))
    common = next((t - 1 for t in range(1, boundary + 1)
                   if left.timeline[t] != right.timeline[t]), boundary)
    return dict(frame=frame, selected=selected, trial=trial, identical_pictures_through=common,
                both_taps_seen=common == frame + 4 and selected["verified"] and trial["verified"])
