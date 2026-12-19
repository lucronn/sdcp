"""Read the controller crops and match their landmark positions in the public viewer."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
steps = run_path(str(HERE.parent / "verify.py"))
video = run_path(str(HERE.parents[1] / "sideways-jump" / "spectator.py"))


def verify():
    frames, pictures = video["read"](HERE / "spectator.tar.xz")
    moves = {}
    last_viewer_frame = -1
    with tarfile.open(HERE / "originals.tar.gz") as tape:
        def read(name):
            return tape.extractfile("evidence/" + name).read()

        entry = json.loads(read("entry.json"))
        before, after = entry["before"], entry["after"]
        assert entry["control"] == {"type": "button", "code": "left"} and entry["down"] < entry["up"]
        assert before["frame"] < after["frame"] and before["view"] == after["view"]
        assert before["surface"] == after["surface"]
        assert before["timestamp_ns"] < entry["input_start_ns"] < entry["input_end_ns"] < after["timestamp_ns"]
        for r in (before, after):
            pixels = Image.open(BytesIO(read(r["file"]))).convert("RGBA").tobytes()
            assert sha256(pixels).hexdigest() == r["sha256"]
        assert read("first-panel.png") == read(before["file"])
        previous_ns = after["timestamp_ns"]
        for name in ("left", "right"):
            observed = json.loads(read(name + ".json"))
            rows = observed["rows"]
            assert rows[0]["observed_ns"] > previous_ns
            previous_ns = rows[-1]["observed_ns"]
            result = steps["measure"](read, name)
            first, *rest = result["inputs"]
            assert first == {"left": "KeyA", "right": "KeyD"}[name] and rest
            assert result["result"] == "returned"
            x, y, width, height = observed["bounds"]
            bounds = (x, y - 80, x + width, y - 80 + height)
            public = {k: steps["grey"](Image.open(BytesIO(im)).crop(bounds)) for k, im in pictures.items()}
            ref = steps["grey"](Image.open(BytesIO(read(rows[0]["file"]))))
            matches = []
            for row in rows:
                native = steps["grey"](Image.open(BytesIO(read(row["file"]))))
                errors = {k: float(np.abs(native - grey).mean()) for k, grey in public.items()}
                index = min(range(last_viewer_frame + 1, len(frames)), key=lambda i: errors[frames[i]["picture"]])
                key = frames[index]["picture"]
                assert errors[key] < 3, (name, row["file"], errors[key])
                position = steps["controller_patch"](ref, public[key], *observed["reference_top_left"])
                assert abs(position - row["x"]) <= 2
                matches.append(dict(viewer_frame=index, x=position, gray_error=round(errors[key], 2)))
                last_viewer_frame = index
            result["independent_positions"] = matches
            result["correction_ms"] = [round((r["input_start_ns"] - prev["observed_ns"]) / 1e6, 1)
                                       for prev, r in zip(rows[2:], rows[3:]) if "key" in r]
            moves[name] = result
    return dict(moves=moves, viewer_frames=len(frames), distinct=len(pictures),
                viewer_seconds=round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2))


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
