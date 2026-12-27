"""Measure the first full view of an entering piece on two recorded 20 Hz clocks."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from typing import NamedTuple

import numpy as np
from PIL import Image

sys.path.append(str(Path(__file__).resolve().parents[1] / "entry-frame"))
from score import PLACEMENT, acknowledged, contents
from measure import board

sys.path.append(str(PLACEMENT / "rotation"))
from rotations import contiguous


class Recording(NamedTuple):
    seed: int
    packets: list
    turns: list
    timeline: dict[int, str]
    pictures: dict[str, bytes]

    def board_at(self, frame):
        return read_board(self.pictures[self.timeline[frame]])


def recording(path):
    files = contents(path)
    run = json.loads(files["practice.json"])
    packets = json.loads(files["pictures.json"])
    turns = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
    info = packets[0]["info"]
    if (info["width"], info["height"], info["fps"], info["grid_frames"]) != (848, 720, 20, 4):
        raise ValueError("Unexpected court or camera cadence")
    timeline = {}
    pictures = {}
    for index, (packet, turn) in enumerate(zip(packets, turns, strict=True), 1):
        frame = index * 4
        if packet["frame"] != frame or turn["frame"] != frame:
            raise ValueError(f"Missing decision at frame {frame}")
        for tick, (seconds, digest) in zip(range(frame - 3, frame + 1), packet["recent"], strict=True):
            if seconds != tick / 20:
                raise ValueError(f"Incorrect camera time at frame {tick}")
            if digest not in pictures:
                jpeg = files[f"pictures/{digest}.jpg"]
                if sha256(jpeg).hexdigest() != digest:
                    raise ValueError(f"Incorrect JPEG digest at frame {tick}")
                pictures[digest] = jpeg
            timeline[tick] = digest
        if packet["image"] != timeline[frame] or turn["image_sha256"] != timeline[frame]:
            raise ValueError(f"Incorrect decision picture at frame {frame}")
    return Recording(run["seed"], packets, turns, timeline, pictures)


def read_board(jpeg):
    """Use the referee's court geometry and sample the color of each occupied cell."""
    cells, ended = board(jpeg, (848, 720))
    if ended:
        raise ValueError("Game ended during entry")
    with Image.open(BytesIO(jpeg)) as image:
        pixels = image.convert("RGB").load()
        return {
            (row, col): pixels[264 + 16 + 32 * col, 40 + 16 + 32 * row]
            for row, col in cells
        }


def same_color(colors):
    return np.ptp(np.asarray(colors, dtype=np.int16), axis=0).max() <= 50


def full_view(camera, frame, entry, strip, pile):
    """Stop at the first change to the strip, even if that change is ambiguous."""
    below = {(1, column) for _, column in strip}
    last = camera.timeline[frame]
    for tick in range(frame + 1, len(camera.timeline) + 1):
        if camera.timeline[tick] != last:
            last = camera.timeline[tick]
            seen = camera.board_at(tick)
            if not pile <= seen.keys() or any(not same_color([seen[p], entry[p]]) for p in pile):
                raise ValueError(f"Pile changed at frame {tick}")
            moving = seen.keys() - pile
            colors = [entry[p] for p in strip] + [seen[p] for p in moving]
            if not same_color(colors):
                raise ValueError(f"Piece color changed at frame {tick}")
            if moving != strip:
                if (len(moving) != 4 or not contiguous(moving)
                        or {p for p in moving if p[0] != 0} != below):
                    raise ValueError(f"Unmatched piece at frame {tick}")
                return tick, [list(p) for p in sorted(moving)]
        # The decision uses the picture drawn before that decision's key.
        if tick % 4 == 0 and camera.turns[tick // 4 - 1]["tool"] != "skip":
            raise ValueError(f"Another input preceded full visibility at frame {tick}")
    raise ValueError("Camera ended before full visibility")


def compare_entry(control: Path, trial: Path) -> dict:
    """Compare an ordinary wait with a single Down press on the same partial entry."""
    if not __debug__:
        raise RuntimeError("Run with assertions enabled for picture geometry checks")
    failures = []
    result = dict(frame=None, matched=False, control_full=None, trial_full=None,
                  saved_s=None, failures=failures)
    try:
        left = recording(control)
        right = recording(trial)
        cameras = (("control", left), ("trial", right))
        if left.seed != right.seed:
            raise ValueError("Different seeds")
        pairs = zip(left.turns, right.turns, strict=True)
        for i, (a, b) in enumerate(pairs):
            if (a["tool"], a["params"]) != (b["tool"], b["params"]):
                break
        else:
            raise ValueError("No changed command")
        frame = a["frame"]
        result.update(frame=frame, seed=left.seed, control_request=[a["tool"], a["params"]],
                      trial_request=[b["tool"], b["params"]])
        for tick in range(1, frame + 1):
            if left.timeline[tick] != right.timeline[tick]:
                raise ValueError(f"Different pictures at frame {tick}")
        result["shared_pictures"] = frame
        if (result["control_request"] != ["skip", {}]
                or result["trial_request"] != ["press_key", {"key": "ArrowDown"}]):
            raise ValueError("First change was not a single Down in place of a wait")
        for role, camera in cameras:
            turns = camera.turns
            if i == 0 or turns[i - 1]["tool"] != "skip" or not acknowledged(turns[i - 1], turns[i]):
                raise ValueError(f"{role} has no acknowledged preceding wait")
            packet = camera.packets[i]
            if (packet["held"]["keys"] or packet["held"]["buttons"]
                    or any(step["keys"] or step["buttons"] for step in packet["program"])):
                raise ValueError(f"{role} had pending input")
            if i + 1 >= len(turns) or not acknowledged(turns[i], turns[i + 1]):
                raise ValueError(f"{role} has no valid receipt at frame {frame + 4}")
            receipt = turns[i + 1]["previous"]
            result[role + "_receipt"] = {k: receipt[k] for k in ("tool", "frame", "run_frame", "received_frame")}

        result.update(previous_jpeg=left.timeline[frame - 4], entry_jpeg=left.timeline[frame])
        previous = left.board_at(frame - 4)
        entry = left.board_at(frame)
        strip = {p for p in entry if p[0] == 0}
        pile = entry.keys() - strip
        if not pile or pile != previous.keys() or any(not same_color([previous[p], entry[p]]) for p in pile):
            raise ValueError("Lower pile did not match the previous decision")
        if (len(strip) not in (2, 3) or not contiguous(strip)
                or not same_color([entry[p] for p in strip]) or min(row for row, _ in pile) < 8):
            raise ValueError("Entry lacks a clear, uniformly colored two- or three-cell strip")
        result.update(strip_columns=sorted(col for _, col in strip), pile_cells=len(pile))
        for role, camera in cameras:
            try:
                full, piece = full_view(camera, frame, entry, strip, pile)
                result[role + "_full"] = full
                result[role + "_full_jpeg"] = camera.timeline[full]
                result[role + "_piece_row_column"] = piece
            except ValueError as exc:
                failures.append(f"{role} camera: {exc}")
        if not failures:
            if result["control_piece_row_column"] != result["trial_piece_row_column"]:
                raise ValueError("Different fully visible pieces")
            result["saved_s"] = (result["control_full"] - result["trial_full"]) / 20
            result["matched"] = True
    except (AssertionError, KeyError, ValueError) as exc:
        failures.append(str(exc) or "Invalid court picture")
    return result
