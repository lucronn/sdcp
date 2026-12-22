"""Test last-lane forecasts against original May cameras withheld for one turn."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
from types import ModuleType

import numpy as np
from PIL import Image


BASE = "606f0474e4accfd4213e1a177a0223f3d48c4cf753783e0caec575198125bda3"
TRIAL = "9befac134ffb5cf658265b05e233ef5590b886810c30110ee5ca27d234789828"


def load_reader(book):
    raw = book.read_bytes()
    digest = sha256(raw).hexdigest()
    if digest not in (BASE, TRIAL):
        raise ValueError("Unexpected study notebook")
    (cell,) = [c for c in json.loads(raw)["cells"] if c["id"] == "moving-lanes"]
    header, source = "".join(cell["source"]).split("\n", 1)
    assert header == "%%writefile moving_lanes.py"
    module = ModuleType("moving_lanes_" + digest[:8])
    sys.modules[module.__name__] = module
    exec(compile(source, str(book) + "/moving_lanes.py", "exec"), module.__dict__)
    return module, digest


def measure(game, book):
    reader, digest = load_reader(book)
    packets = json.loads((game / "pictures.json").read_bytes())
    assert json.loads((game / "practice.json").read_bytes())["notebook_sha256"] == BASE
    frames = {round(t * 20): h for p in packets for t, h in p["recent"]}

    def original(key):
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    court = None
    eligible = supported = true_positive = false_positive = false_negative = true_negative = 0
    for packet in packets:
        first_time, first_key = packet["recent"][0]
        before = reader.half_image(original(first_key))
        now = reader.half_image(original(packet["image"]))
        court = court or reader.PaintedCourt.calibrate(before, now)
        if court is None:
            continue
        active = court.read(now)
        if active is None or active.row != 2:
            continue
        old = court.read(before)
        if old is None:
            continue
        lanes = reader.lanes_before_move(old, active, packet["seconds"] - first_time, reader.painted_shift)
        future = frames.get(packet["frame"] + 4)
        if lanes is None or future is None:
            continue
        lane = lanes[1]
        eligible += 1
        if not any(b - a >= active.pitch * .5 for a, b in lane.spans):
            continue
        supported += 1
        # The external referee samples the visually identified log lane center in the
        # full-resolution original. Discard columns outside the previous camera.
        xs = np.arange(22, 849, 6)
        projected = xs / 2 - active.left - lane.speed * .2
        inside = (projected >= 3) & (projected < active.width - 3)
        predicted = np.zeros(xs.shape, dtype=bool)
        for left, right in lane.spans:
            predicted |= (projected >= left) & (projected < right)
        with Image.open(BytesIO(original(future))) as jpeg:
            pixels = np.asarray(jpeg.convert("RGB"), dtype=np.int16)[[81, 87]][:, xs]
        red, green, blue = pixels.transpose(2, 0, 1)
        water = (blue - red > 100) & (blue - green > 100)
        # Edge samples where the two scanlines disagree are ambiguous.
        inside &= water[0] == water[1]
        actual = ~water[0]
        true_positive += int(np.sum(inside & predicted & actual))
        false_positive += int(np.sum(inside & predicted & ~actual))
        false_negative += int(np.sum(inside & ~predicted & actual))
        true_negative += int(np.sum(inside & ~predicted & ~actual))
    return {
        "notebook": digest, "eligible_turns": eligible, "with_wide_support": supported,
        "forecast_seconds": .2, "true_support": true_positive, "false_support": false_positive,
        "missed_support": false_negative, "true_water": true_negative,
    }


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("book", type=Path)
    args = cli.parse_args()
    print(json.dumps(measure(args.game, args.book), indent=2))
