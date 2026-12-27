"""Check the hidden landing and time the next piece from the organizer camera."""
from collections import Counter
from pathlib import Path
import sys

sys.path.append(str(Path(__file__).resolve().parents[1] / "early-reveal"))
from visibility import acknowledged, contiguous, full_view, recording, same_color

__all__ = ["entry", "recording"]
DOWN = ("press_key", {"key": "ArrowDown"})
WAIT = ("skip", {})


def landing(camera, frame):
    """Use the picture of the old pile alone to isolate both poses in (row, column)."""
    before = camera.board_at(frame - 8)
    landed = camera.board_at(frame - 5)
    old = camera.board_at(frame - 4)
    if not old.keys() <= before.keys() & landed.keys() or any(
        not same_color([old[p], before[p], landed[p]]) for p in old
    ):
        raise ValueError("Old pile changed during the drop")
    moving = before.keys() - old.keys()
    resting = landed.keys() - old.keys()
    if (len(moving) != 4 or not contiguous(moving)
            or resting != {(r + 1, c) for r, c in moving}
            or not same_color([before[p] for p in moving] + [landed[p] for p in resting])):
        raise ValueError("Missing a four-cell piece one row lower")
    if not any(r == 19 or (r + 1, c) in old for r, c in resting):
        raise ValueError("Landing has no support")

    rows = sorted(r for r, n in Counter(r for r, _ in landed).items() if n == 10)
    if not set(rows) <= {r for r, _ in resting}:
        raise ValueError("A completed row predates the landing")
    shifted = {(r + sum(line > r for line in rows), c): color
               for (r, c), color in landed.items() if r not in rows}
    return rows, shifted


def entry(camera, frame):
    """Verify a trial tap or selected wait, including the preceding Down and skip."""
    if not __debug__:
        raise RuntimeError("Run with assertions enabled for camera geometry checks")
    if type(frame) is not int or frame % 4 or not 12 <= frame <= len(camera.timeline):
        raise ValueError("Expected a decision frame with two earlier decisions")
    index = frame // 4 - 1
    down, wait, turn = camera.turns[index - 2:index + 1]
    if ((down["tool"], down["params"]) != DOWN or not acknowledged(down, wait)
            or wait["previous"]["run_frame"] > frame - 5):
        raise ValueError("No confirmed Down by the landing picture")
    if (wait["tool"], wait["params"]) != WAIT or not acknowledged(wait, turn):
        raise ValueError("Missing acknowledged wait after landing")
    command = turn["tool"], turn["params"]
    if command not in (DOWN, WAIT):
        raise ValueError("Expected one Down or a wait")
    if "down arrow moves it down faster" not in camera.packets[0]["info"]["controls"].lower():
        raise ValueError("No documented soft drop")
    packet = camera.packets[index]
    if any(step["keys"] or step["buttons"] for step in [packet["held"], *packet["program"]]):
        raise ValueError("Input already active on entry")
    receipt = None
    if index + 1 < len(camera.turns):
        following = camera.turns[index + 1]
        if not acknowledged(turn, following):
            raise ValueError("Invalid entry receipt")
        receipt = following["previous"]

    rows, shifted = landing(camera, frame)
    seen = camera.board_at(frame)
    strip = {p for p in seen if p[0] == 0}
    pile = seen.keys() - strip
    if pile != shifted.keys() or any(not same_color([shifted[p], seen[p]]) for p in pile):
        raise ValueError("The new pile differs from the shifted landing")
    if (len(strip) not in (2, 3) or not contiguous(strip)
            or not same_color([seen[p] for p in strip]) or any(r < 8 for r, _ in pile)):
        raise ValueError("No clear two- or three-cell entry")

    pictures = dict(before=camera.timeline[frame - 8], landing=camera.timeline[frame - 5],
                    blank=camera.timeline[frame - 4], entry=camera.timeline[frame])
    result = dict(frame=frame, role="trial" if command == DOWN else "selected",
                  receipt_frame=receipt["frame"] if receipt else None, clears=len(rows), rows=rows,
                  strip_columns=sorted(c for _, c in strip), pile_cells=len(pile), pictures=pictures)
    try:
        full, piece = full_view(camera, frame, seen, strip, pile)
    except ValueError as exc:
        # In three-minute runs the last supplied picture is at 179.8 seconds.
        if (command != WAIT or len(camera.timeline) != 3596
                or str(exc) != "Camera ended before full visibility"):
            raise
        return dict(result, full_frame=None, piece_row_column=None, wait_s=None,
                    clock_ended=True, observed_wait_s=(len(camera.timeline) - frame) / 20)
    if command == DOWN and receipt["run_frame"] > full:
        raise ValueError("The piece appeared before the tap ran")
    pictures["full"] = camera.timeline[full]
    return dict(result, full_frame=full, piece_row_column=piece, wait_s=(full - frame) / 20,
                clock_ended=False)
