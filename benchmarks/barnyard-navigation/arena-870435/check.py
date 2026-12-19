"""Remeasure two sideways return attempts from the guest and the public spectator."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent
shared = run_path(str(HERE.parent / "ember-jump-and-return" / "check.py"))


def check():
    frames, pictures = shared["read"](HERE / "spectator.tar.xz")
    last_index = -1
    outcomes = {}
    with tarfile.open(HERE / "originals.tar.gz") as archive:

        def raw(name):
            return archive.extractfile("evidence/" + name).read()

        entry = json.loads(raw("entry.json"))
        before, after = entry["before"], entry["after"]
        assert entry["control"] == {"type": "button", "code": "left"}
        assert entry["down"] < entry["up"] and before["frame"] < after["frame"]
        assert before["surface"] == after["surface"] and before["view"] == after["view"]
        assert (
            before["timestamp_ns"]
            < entry["input_start_ns"]
            < entry["input_end_ns"]
            < after["timestamp_ns"]
        )
        for image in (before, after):
            with Image.open(BytesIO(raw(image["file"]))) as sample:
                assert (
                    sha256(sample.convert("RGBA").tobytes()).hexdigest()
                    == image["sha256"]
                )
        assert raw(before["file"]) == raw("first-panel.png")
        last_ns = after["timestamp_ns"]
        for label, first_key in (("step-left", "KeyA"), ("step-right", "KeyD")):
            record = json.loads(raw(label + ".json"))
            rows = record["rows"]
            assert rows[0]["observed_ns"] > last_ns
            last_ns = rows[-1]["observed_ns"]
            assert record["bounds"] == [430, 345, 250, 160]
            reference = record["reference_top_left"]
            samples = [
                shared["grey"](Image.open(BytesIO(raw(row["file"])))) for row in rows
            ]
            native = [
                shared["step_tools"]["controller_patch"](samples[0], sample, *reference)
                for sample in samples
            ]
            assert native == [r["x"] for r in rows] and native[0] == native[1]
            for prev, row in zip(rows, rows[1:]):
                assert (
                    prev["frame"] < row["frame"]
                    and prev["observed_ns"] < row["observed_ns"]
                )
                if "key" in row:
                    assert row["key"] in ("KeyA", "KeyD") and row["down"] < row["up"]
                    assert (
                        prev["observed_ns"]
                        < row["input_start_ns"]
                        < row["input_end_ns"]
                        < row["observed_ns"]
                    )
            keys = [r["key"] for r in rows if "key" in r]
            assert keys[0] == first_key
            indices, viewer, errors = shared["matches"](
                frames[last_index + 1 :], pictures, record["bounds"], samples
            )
            indices = [i + last_index + 1 for i in indices]
            last_index = indices[-1]
            public = [
                shared["step_tools"]["controller_patch"](viewer[0], im, *reference)
                for im in viewer
            ]
            assert all(abs(a - b) <= 2 for a, b in zip(native, public, strict=True))
            distance = abs(native[-1] - native[1])
            assert (distance <= 4) == (record["result"] == "returned")
            outcomes[label] = dict(
                inputs=keys,
                elapsed_seconds=round(
                    (rows[-1]["observed_ns"] - rows[0]["observed_ns"]) / 1e9, 2
                ),
                observed=native,
                spectator=public,
                spectator_frames=indices,
                mean_gray_errors=errors,
                outbound_pixels=native[2] - native[1],
                settled_error_pixels=distance,
                within_four_pixels=distance <= 4,
            )
    return dict(
        spectator_deliveries=len(frames),
        distinct_game_pictures=len(pictures),
        spectator_seconds=round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2),
        moves=outcomes,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
