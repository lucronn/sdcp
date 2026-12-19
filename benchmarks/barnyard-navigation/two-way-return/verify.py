"""Check physical key receipts and follow separate patches in the recorded game pictures."""
from hashlib import sha256
from io import BytesIO
import json
import sys
import tarfile
from pathlib import Path
from statistics import median

import numpy as np
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "sideways-jump"))
from patch_motion import HEIGHT, WIDTH, grey, locate


def controller_patch(reference, frame, x, y):
    patch = reference[y:y + 36, x:x + 56]

    def difference(dx, dy):
        sample = frame[y + dy:y + dy + 36, x + dx:x + dx + 56]
        return float(np.abs(sample - patch).mean()), dx, dy

    _, h, v = min(difference(dx, dy) for dx in range(-64, 65, 2) for dy in range(-9, 10, 2))
    _, h, _ = min(difference(dx, dy) for dx in range(h - 1, h + 2) for dy in range(v - 1, v + 2))
    return x + 28 + h


def measure(read, name):
    record = json.loads(read(name + ".json"))
    assert record["bounds"] == [430, 345, 250, 160]
    left, top, width, height = record["bounds"]
    rows = record["rows"]
    pictures = []
    for i, row in enumerate(rows):
        with Image.open(BytesIO(read(row["file"]))) as im:
            assert im.size == (width, height)
            pictures.append(grey(im))
        if i:
            prev = rows[i - 1]
            assert prev["frame"] < row["frame"] and prev["observed_ns"] < row["observed_ns"]
        if "key" in row:
            assert row["key"] in ("KeyA", "KeyD") and row["down"] < row["up"]
            assert prev["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
    for row, frame in zip(rows, pictures, strict=True):
        assert row["cursor"][1] > top + height + 24
        assert controller_patch(pictures[0], frame, *record["reference_top_left"]) == row["x"]
    controls = [r["key"] for r in rows if "key" in r]
    result = {
        "result": record["result"],
        "inputs": controls,
        "seconds": round((rows[-1]["observed_ns"] - rows[0]["observed_ns"]) / 1e9, 2) if rows else None,
        "tracked_positions": [r["x"] for r in rows],
        "separate_patches_tested": 0,
        "separate_patches_moving_with_step": [],
    }
    if not controls or len(rows) < 3:
        return result
    anchor = record["reference_top_left"]
    sign = 1 if controls[0] == "KeyA" else -1
    for y in (12, 42, 72, 102, 132):
        for x in (32, 68, 104, 140, 176, 212):
            if not (x + WIDTH <= anchor[0] or x >= anchor[0] + 56
                    or y + HEIGHT <= anchor[1] or y >= anchor[1] + 36):
                continue
            result["separate_patches_tested"] += 1
            offsets = [
                locate(pictures[0], im, x, y, [row["cursor"][0] - left, row["cursor"][1] - top])
                for row, im in zip(rows, pictures, strict=True)
            ]
            if (any(d is None for d in offsets) or max(map(abs, offsets[1])) > 2
                or offsets[2][0] * sign < 4 or abs(offsets[2][1]) > 3):
                continue
            result["separate_patches_moving_with_step"].append({"xy": [x, y], "offsets": offsets})
    verified = result["separate_patches_moving_with_step"]
    if len(verified) >= 3:
        result["median_separate_patch_x"] = [median(z["offsets"][i][0] for z in verified) for i in range(len(rows))]
        result["separate_patches_back_within_two_pixels"] = sum(max(map(abs, z["offsets"][-1])) <= 2 for z in verified)
    return result


def verify():
    source = Path(__file__).with_name("originals.tar.gz")
    with tarfile.open(source) as tape:
        def read(name):
            return tape.extractfile("evidence/" + name).read()

        entry = json.loads(read("entry.json"))
        assert entry["control"] == {"type": "button", "code": "left"}
        before, after = entry["before"], entry["after"]
        assert before["surface"] == after["surface"] and before["frame"] < after["frame"]
        assert before["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < after["timestamp_ns"]
        for point in (before, after):
            with Image.open(BytesIO(read(point["file"]))) as im:
                assert sha256(im.convert("RGBA").tobytes()).hexdigest() == point["sha256"]
        last = after["timestamp_ns"]
        trials = {}
        for name in ("step-right", "settled-right", "settled-left"):
            rows = json.loads(read(name + ".json"))["rows"]
            assert rows[0]["observed_ns"] > last
            last = rows[-1]["observed_ns"]
            trials[name] = measure(read, name)
    assert trials["step-right"]["inputs"] == []
    for name in ("settled-right", "settled-left"):
        trial = trials[name]
        positions = trial["tracked_positions"]
        assert trial["result"] == "returned" and positions[0] == positions[1] == positions[-1]
        assert len(trial["separate_patches_moving_with_step"]) >= 3
        assert trial["median_separate_patch_x"][-1] == 0
    return trials


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
