"""Compare both court readings on the current and oldest camera supplied at each turn."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys

import numpy as np


def reader(source, name):
    spec = spec_from_file_location(name, source / "moving_lanes.py")
    module = module_from_spec(spec)
    sys.modules[name] = module
    spec.loader.exec_module(module)
    return module


def same_board(earlier, revised):
    if earlier is None or revised is None:
        return earlier is revised
    fixed = ("left", "top", "pitch", "width", "x", "row", "divider", "banks", "goals")
    return (all(getattr(earlier, k) == getattr(revised, k) for k in fixed)
            and np.array_equal(earlier.strips, revised.strips)
            and np.array_equal(earlier.visible, revised.visible))


def check(modules, directory):
    courts = [None, None]
    counters = {"pictures": 0, "readable": 0, "unreadable": 0, "different": 0, "first_difference": None}
    manifest = (directory / "pictures.json").read_bytes()
    for packet in json.loads(manifest):
        keys = (packet["recent"][0][1], packet["image"])
        pixels = []
        for key in keys:
            data = (directory / "pictures" / (key + ".jpg")).read_bytes()
            assert sha256(data).hexdigest() == key
            pixels.append(modules[0].half_image(data))
        for i, module in enumerate(modules):
            if courts[i] is None:
                courts[i] = module.PaintedCourt.calibrate(*pixels)
        for key, image in zip(keys, pixels, strict=True):
            old, new = [court.read(image) if court is not None else None for court in courts]
            counters["pictures"] += 1
            counters["readable" if old else "unreadable"] += 1
            if not same_board(old, new):
                counters["different"] += 1
                if counters["first_difference"] is None:
                    counters["first_difference"] = {"turn_frame": packet["frame"], "jpeg": key}
    return {**counters, "camera_sha256": sha256(manifest).hexdigest()}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("earlier", "revised", "games"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    players = [reader(args.earlier, "earlier_lanes"), reader(args.revised, "revised_lanes")]
    result = {name: check(players, args.games / name) for name in ("edge-1-march", "edge-1-may", "edge-1-june")}
    print(json.dumps(result, indent=2))
