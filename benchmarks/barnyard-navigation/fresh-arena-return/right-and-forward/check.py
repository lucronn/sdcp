"""Reconcile game movements with the pictures that the public viewer actually delivered."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from statistics import median
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
ARENA = HERE.parent.parent
tracking = run_path(str(ARENA / "two-way-return/verify.py"))
read_viewer = run_path(str(ARENA / "sideways-jump/spectator.py"))["read"]


def barrier_width(pixels):
    # On the barrier's light face, measure the inner edges of its two dark posts.
    widths = []
    for row in pixels[96:105]:
        left = 10 + np.flatnonzero(row[10:40] > 145)[0]
        right = 200 + np.flatnonzero(row[200:235] > 145)[-1]
        widths.append(int(right - left + 1))
    return median(widths)


def check():
    frames, jpegs = read_viewer(HERE / "spectator.tar.xz")
    with (
        tarfile.open(HERE / "originals.tar.gz") as tape,
        tarfile.open(HERE.parent / "fresh-round.tar.gz") as prior,
    ):
        for name in ("guard.py", "crate.py"):
            assert tape.extractfile(name).read() == prior.extractfile(name).read()

        def read(name):
            return tape.extractfile("evidence/" + name).read()

        def picture(name):
            return Image.open(BytesIO(read(name))).convert("RGB")

        def checked_move(name, event):
            move = json.loads(read(name + ".json"))
            a, b = move["before"], move["after"]
            assert move["control"] == event and move["down"] < move["up"]
            assert (
                a["frame"] < b["frame"]
                and a["surface"] == b["surface"]
                and a["view"] == b["view"]
            )
            assert (
                a["timestamp_ns"]
                < move["input_start_ns"]
                < move["input_end_ns"]
                < b["timestamp_ns"]
            )
            for row in (a, b):
                assert (
                    sha256(picture(row["file"]).convert("RGBA").tobytes()).hexdigest()
                    == row["sha256"]
                )
            return move

        entry = checked_move("entry", {"type": "button", "code": "left"})
        idle = json.loads(read("right.json"))["rows"]
        assert [r["x"] for r in idle] == [128, None] and all(
            "key" not in r for r in idle
        )
        assert (
            entry["after"]["timestamp_ns"]
            < idle[0]["observed_ns"]
            < idle[1]["observed_ns"]
        )
        step = json.loads(read("settled-right.json"))
        assert idle[-1]["observed_ns"] < step["rows"][0]["observed_ns"]
        measured = tracking["measure"](read, "settled-right")
        assert (
            measured["inputs"] == ["KeyD", "KeyA"] and measured["result"] == "returned"
        )
        moving = measured.pop("separate_patches_moving_with_step")
        measured["independent_patches_tracked"] = len(moving)
        timings = []
        for prev, row in zip(step["rows"], step["rows"][1:]):
            if "key" in row:
                timings.append(
                    {
                        "key": row["key"],
                        "picture_to_key_down_ms": round(
                            (row["input_start_ns"] - prev["observed_ns"]) / 1e6, 1
                        ),
                        "key_down_to_release_ms": round(
                            (row["input_end_ns"] - row["input_start_ns"]) / 1e6, 1
                        ),
                        "release_to_next_picture_ms": round(
                            (row["observed_ns"] - row["input_end_ns"]) / 1e6, 1
                        ),
                    }
                )
        measured["timing"] = timings

        walk = checked_move("approach", {"type": "key", "code": "KeyW"})
        settled = json.loads((HERE / "settled.json").read_bytes())
        assert step["rows"][-1]["observed_ns"] < walk["before"]["timestamp_ns"]
        assert walk["after"]["timestamp_ns"] < settled["timestamp_ns"]
        assert (
            walk["after"]["surface"] == settled["surface"]
            and walk["after"]["view"] == settled["view"]
        )
        assert (
            sha256(picture(settled["file"]).convert("RGBA").tobytes()).hexdigest()
            == settled["sha256"]
        )
        approach = [walk["before"], walk["after"], settled]
        assess = [
            ([*idle, *step["rows"]], step["bounds"]),
            (approach, settled["bounds"]),
        ]
        seen, index, widths = {}, -1, []
        for rows, (x, y, width, height) in assess:
            box = x, y - 80, x + width, y - 80 + height
            gray = tracking["grey"]
            public = {
                k: gray(Image.open(BytesIO(jpeg)).crop(box))
                for k, jpeg in jpegs.items()
            }
            for row in rows:
                name = row["file"]
                im = gray(picture(name))
                errors = {
                    k: float(np.abs(im - arr).mean()) for k, arr in public.items()
                }
                nearest = min(
                    range(len(frames)), key=lambda j: errors[frames[j]["picture"]]
                )
                key = frames[nearest]["picture"]
                error = errors[key]
                match = {"mean_gray_error": round(error, 2), "matched": error < 3}
                if error < 3:
                    assert index < nearest
                    index = nearest
                    match["frame_index"] = nearest
                    if row in approach:
                        native_width, viewer_width = (
                            barrier_width(im),
                            barrier_width(public[key]),
                        )
                        assert abs(native_width - viewer_width) <= 1
                        widths.append({"native": native_width, "viewer": viewer_width})
                    elif row in step["rows"]:
                        match["x"] = tracking["controller_patch"](
                            gray(picture(step["rows"][0]["file"])),
                            public[key],
                            *step["reference_top_left"],
                        )
                        assert abs(match["x"] - row["x"]) <= 2
                seen[name] = match
        assert len(widths) == 3 and all(
            seen[r["file"]]["matched"] for r in step["rows"]
        )
        return {
            "start": {"positions": [r["x"] for r in idle], "movement_keys": 0},
            "right_and_return": measured,
            "forward": {
                "key_ms": round(
                    (walk["input_end_ns"] - walk["input_start_ns"]) / 1e6, 1
                ),
                "barrier_face_width_px": widths,
            },
            "viewer": {
                "frames": len(frames),
                "different_game_pictures": len(jpegs),
                "seconds": round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 2),
                "matches": seen,
            },
        }


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
