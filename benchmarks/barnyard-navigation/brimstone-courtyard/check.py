"""Verify one corrective step from the game crops, physical key receipts and public video."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
prior = run_path(str(HERE.parent / "ember-jump-and-return" / "check.py"))


def upright(image):
    """Find the dark left edge of the crate's upright below the striped top."""
    edge = np.asarray(image.convert("RGB"), dtype=np.int16)[148:155, 3:60, 0]
    crossings = np.diff(edge, axis=1) < -50
    assert np.all(crossings.sum(axis=1) == 1)
    return int(np.median(crossings.argmax(axis=1) + 4))


def check():
    frames, pictures = prior["read"](HERE / "spectator.tar.xz")
    with tarfile.open(HERE / "originals.tar.gz") as source:

        def read(name):
            return source.extractfile("evidence/" + name).read()

        def picture(name):
            with Image.open(BytesIO(read(name))) as im:
                return im.convert("RGB")

        previous = 0
        for name, code in (
            ("entry", "left"),
            ("advance-one", "KeyW"),
            ("advance-two", "KeyW"),
        ):
            receipt = json.loads(read(name + ".json"))
            before, after = receipt["before"], receipt["after"]
            assert receipt["control"] == {
                "type": "button" if name == "entry" else "key",
                "code": code,
            }
            assert receipt["down"] < receipt["up"]
            assert (
                previous
                < before["timestamp_ns"]
                < receipt["input_start_ns"]
                < receipt["input_end_ns"]
                < after["timestamp_ns"]
            )
            assert (
                before["surface"] == after["surface"]
                and before["view"] == after["view"]
                and before["frame"] < after["frame"]
            )
            for row in (before, after):
                assert (
                    sha256(picture(row["file"]).convert("RGBA").tobytes()).hexdigest()
                    == row["sha256"]
                )
            if name == "entry":
                assert read(before["file"]) == read("first-panel.png")
                entry_end = after["timestamp_ns"]
            if name == "advance-one":
                walk_start = before["timestamp_ns"]
            previous = after["timestamp_ns"]

        failed = json.loads(read("first-right.json"))
        assert failed["result"] == "outbound displacement unverified"
        assert [r.get("key") for r in failed["rows"]] == [None, None, "KeyD"]
        assert failed["rows"][2]["x"] is None
        record = json.loads(read("then-left.json"))
        measured = prior["step_tools"]["measure"](read, "then-left")
        rows = record["rows"]
        assert (
            entry_end
            < failed["rows"][0]["observed_ns"]
            < failed["rows"][2]["observed_ns"]
            < rows[0]["observed_ns"]
        )
        assert rows[-1]["observed_ns"] < walk_start
        assert measured["result"] == "returned" and measured["inputs"] == [
            "KeyA",
            "KeyD",
        ]
        box = record["bounds"]
        native = [picture(r["file"]) for r in rows]
        path, _, errors = prior["matches"](
            frames, pictures, box, [prior["grey"](im) for im in native]
        )
        x, y, w, h = box
        bounds = (x, y - 80, x + w, y + h - 80)
        public = [
            Image.open(BytesIO(pictures[frames[i]["picture"]])).crop(bounds)
            for i in path
        ]
        ledge = [upright(im) for im in native]
        viewer_edge = [upright(im) for im in public]
        assert all(abs(a - b) <= 1 for a, b in zip(ledge, viewer_edge, strict=True))
        assert (
            ledge[0] == ledge[1]
            and ledge[2] - ledge[1] >= 10
            and abs(ledge[-1] - ledge[1]) <= 2
        )
        return {
            "first_right_step": failed["result"],
            "tracked_patch_x": measured["tracked_positions"],
            "crate_edge_x": ledge,
            "spectator_edge_x": viewer_edge,
            "spectator_frames_for_return": path,
            "spectator_mean_gray_errors": errors,
            "picture_to_correction_ms": round(
                (rows[3]["input_start_ns"] - rows[2]["observed_ns"]) / 1e6, 1
            ),
            "return_seconds": measured["seconds"],
            "following_forward_keypresses": 2,
            "spectator_deliveries": len(frames),
            "distinct_spectator_pictures": len(pictures),
            "spectator_seconds": round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2),
        }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
