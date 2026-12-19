"""Remeasure the sideways jump and subsequent return from both recordings."""

from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-jump"))
from measure_run import analyze
from patch_motion import grey, locate
from spectator import read

step_tools = run_path(str(HERE.parent / "two-way-return" / "verify.py"))


def matches(frames, pictures, box, samples):
    """Minimum total gray error, using a distinct, later delivery for every sample."""
    x, y, w, h = box
    crops = {
        k: grey(Image.open(BytesIO(jpeg)).crop((x, y - 80, x + w, y - 80 + h)))
        for k, jpeg in pictures.items()
    }
    paths = {}
    for sample in samples:
        cost = {k: float(np.abs(sample - crop).mean()) for k, crop in crops.items()}
        next_paths, best = {}, None
        for i, frame in enumerate(frames):
            if not paths:
                best = (0., ())
            elif i - 1 in paths:
                best = paths[i - 1] if best is None else min(best, paths[i - 1])
            if best is not None:
                next_paths[i] = best[0] + cost[frame["picture"]], best[1] + (i,)
        paths = next_paths
    _, path = min(paths.values())
    selected = [crops[frames[i]["picture"]] for i in path]
    errors = [round(float(np.abs(sample - public).mean()), 3)
              for sample, public in zip(samples, selected, strict=True)]
    assert max(errors) < 3, errors
    return list(path), selected, errors


def check():
    source = HERE / "originals.tar.gz"
    jump, images, timing = analyze(source)
    frames, pictures = read(HERE / "spectator.tar.xz")
    with tarfile.open(source) as tape:
        def take(name):
            return tape.extractfile("evidence/" + name).read()

        left = json.loads(take("left.json"))
        rows = left["rows"]
        assert left["result"] == "outbound displacement unverified"
        assert [r.get("key") for r in rows] == [None, None, "KeyA"]
        assert rows[0]["x"] == rows[1]["x"] and rows[2]["x"] is None
        assert rows[1]["observed_ns"] < rows[2]["input_start_ns"] < rows[2]["input_end_ns"] < rows[2]["observed_ns"]
        assert rows[2]["observed_ns"] < timing[0]["ns"]
        right = json.loads(take("right.json"))
        rows = right["rows"]
        assert timing[-1]["ns"] < rows[0]["observed_ns"]
        step = step_tools["measure"](take, "right")
        assert step["result"] == "returned" and step["inputs"] == ["KeyD", "KeyA", "KeyA"]
        originals = [grey(Image.open(BytesIO(take(r["file"])))) for r in rows]
        point = right["reference_top_left"]
        assert max(abs(rows[i]["x"] - rows[0]["x"]) for i in (-1, -2)) <= 2

    # This patch is the top left of a tower in the jump picture.
    xy = [150, 62]
    tower = jump["matching"]["150,62"]
    start = jump["frames"]["idle"]
    peak = next(i for i, pos in enumerate(tower["offsets"][start:], start)
                if pos == tower["at_peak"])
    ji, public, errors = matches(frames, pictures, [390, 268, 248, 240],
                                 [grey(images[i]) for i in (start, peak, len(images) - 1)])
    motion = [locate(public[0], image, *xy) for image in public]
    expected = [[0, 0], tower["at_peak"], tower["final"]]
    assert all(got is not None and max(abs(a - b) for a, b in zip(got, wanted)) <= 2
               for got, wanted in zip(motion, expected, strict=True))
    ri, public, step_errors = matches(frames[ji[-1] + 1:], pictures, right["bounds"], originals)
    ri = [i + ji[-1] + 1 for i in ri]
    measured = [step_tools["controller_patch"](public[0], im, *point) for im in public]
    assert all(abs(a - b) <= 2 for a, b in zip(measured, step["tracked_positions"], strict=True))
    return {
        "first_left_step": left["result"],
        "jump": {"physical_key_ms": jump["control_ms"], "guest_frames": jump["frames"],
                 "matching_scene_patches": len(jump["matching"]), "tested": jump["tested"],
                 "tower_guest_xy": expected, "tower_spectator_xy": motion,
                 "spectator_frames": ji, "spectator_gray_error": errors},
        "return": {"keys": step["inputs"], "guest_x": step["tracked_positions"],
                   "spectator_x": measured, "spectator_frames": ri, "spectator_gray_error": step_errors,
                   "seconds": step["seconds"], "anchor": point,
                   "first_correction_ms": round((rows[3]["input_start_ns"] - rows[2]["observed_ns"]) / 1e6, 1)},
        "viewer": {"frames": len(frames), "different_pictures": len(pictures),
                   "seconds": round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2)},
    }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
