"""Compare the first diverted stair move in two replay-verified practice recordings."""

import json
import sys
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def journey(run, rows, event, repeated):
    from camera_stream import frame_at

    from returns import positions

    start = next(i for i, row in enumerate(rows) if row["frame"] == event["frame"])
    exit_at = start + (4 if repeated else 0)
    if repeated and positions(rows[start : exit_at + 1]) != (event["player"], event["previous"]):
        raise ValueError("Missing second empty return")
    press, wait, arrival = rows[exit_at : exit_at + 3]
    if press["key"] != event["stair_key"] or wait["tool"] != "skip":
        raise ValueError("Expected a stair press and wait")
    for before, after in ((press, wait), (wait, arrival)):
        receipt = after["previous"]
        if (
            receipt.get("ok") is not True
            or receipt["tool"] != before["tool"]
            or after["frame"] != before["frame"] + 4
        ):
            raise ValueError("Missing stair receipt")
    if (
        arrival["hud"]["floor"] != event["hud"]["floor"] + 1
        or arrival["maze_tiles"].index("@") != event["stairs"]
    ):
        raise ValueError("Expected a visible arrival upstairs")

    def camera(frame):
        _, raw = frame_at(run / "decisions.zst", rows, frame)
        return Image.open(BytesIO(raw))

    keys = [row["key"].removeprefix("Arrow") for row in rows[start : exit_at + 1 : 2]]
    return keys, camera(event["frame"]), camera(arrival["frame"]), arrival


def draw_panel(canvas, label, x, name, color, event, target, result):
    keys, picture, upstairs, arrival = result
    label(x, 178, name, 36, color)
    label(x + 640, 178, "   /   ".join(keys), 32, right=True)

    # The practice camera has one row above and below its 30 by 20 board.
    tile = picture.height / 22

    def center(index):
        row, col = divmod(index, 30)
        return picture.width / 2 + (col - 14.5) * tile, (row + 1.5) * tile

    px, py = center(event["player"])
    left, top = round(px) - 182, round(py) - 122
    crop = picture.crop((left, top, left + 320, top + 180))
    canvas.paste(crop.resize((640, 360), Image.Resampling.NEAREST), (x, 220))
    tx, ty = center(target)
    cx, cy = x + 2 * (tx - left), 220 + 2 * (ty - top)
    draw = ImageDraw.Draw(canvas)
    draw.rounded_rectangle((cx - tile, cy - tile, cx + tile, cy + tile), 9, outline=color, width=5)
    tip = cy - tile - 7
    draw.polygon([(cx, tip), (cx - 14, tip - 17), (cx + 14, tip - 17)], fill=color)

    # Retain the original battery readout alongside the measured arrival time.
    battery = upstairs.crop((76, 0, 250, 36))
    canvas.paste(battery.resize((348, 72), Image.Resampling.NEAREST), (x, 604))
    label(x + 640, 640, f"Floor {arrival['hud']['floor']} at {arrival['seconds']:.1f} s", 29, right=True)


def make(bench, parent, trial, output):
    cameras = bench / "maze-flower-approach/shared-arrow/ten-minutes"
    sys.path[:0] = [str(Path(__file__).resolve().parent), str(cameras)]
    from returns import opportunities, read

    old, new = read(parent), read(trial)
    changed = next((i for i, (a, b) in enumerate(zip(old, new)) if a["key"] != b["key"]), None)
    if changed is None:
        raise ValueError("No recorded difference in the two runs")
    turn = old[changed]["frame"]

    def decision(run, rows):
        attempts = json.loads((run / "practice.json").read_bytes())["maze_attempts"]
        return next(e for e in opportunities(rows, attempts) if e["frame"] == turn)

    event = decision(parent, old)
    change = decision(trial, new)
    if (
        not event["repeats"]
        or change["key"] != event["stair_key"]
        or change != dict(event, key=change["key"], repeats=False)
    ):
        raise ValueError("Expected identical camera evidence at the first changed move")
    before = journey(parent, old, event, True)
    after = journey(trial, new, change, False)
    saved = after[-1]["hud"]["battery"] - before[-1]["hud"]["battery"]
    earlier = before[-1]["seconds"] - after[-1]["seconds"]
    if saved <= 0 or earlier <= 0:
        raise ValueError("No measured saving at the stair")

    canvas = Image.new("RGB", (1400, 710), "#111d23")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size, color="#f6f4ee", right=False, bold=True):
        file = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
        font = ImageFont.truetype(str(bench.parent / "site/fonts" / file), size)
        draw.text((x, y), text, fill=color, font=font, anchor="rm" if right else "lm")

    label(44, 56, f"Taking the stairs {earlier:.1f} s earlier saved {saved} charge", 54)
    initial = old[changed - 4]["hud"]["battery"]
    label(
        44,
        114,
        f"Blarglike practice   /   Attempt {event['attempt']}   /   Frame {turn}   /   "
        f"Both returned empty-handed. Charge fell from {initial} to {event['hud']['battery']}.",
        26,
        "#b1c4c8",
        bold=False,
    )
    draw_panel(canvas, label, 44, "Parent", "#f1b779", event, event["previous"], before)
    draw_panel(canvas, label, 716, "Trial", "#88e2ba", change, change["stairs"], after)
    canvas.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("bench", "parent", "trial", "output"):
        cli.add_argument(arg, type=Path)
    make(**vars(cli.parse_args()))
