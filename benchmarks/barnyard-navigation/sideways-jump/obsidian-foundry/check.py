"""Read the tower cap in the original Magadeath jump and the spectator replay."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from spectator import read
from tower_caps import corners


def grey(image):
    return np.asarray(image.convert("L"), dtype=np.int16)


def check():
    with tarfile.open(HERE / "originals.tar.gz") as tape:

        def get(name):
            return tape.extractfile("evidence/" + name).read()

        jump = json.loads(get("sideways.json"))
        entry = json.loads(get("entry.json"))
        assert (
            entry["before"]["timestamp_ns"]
            < entry["input_start_ns"]
            < entry["input_end_ns"]
            < entry["after"]["timestamp_ns"]
        )
        assert entry["down"] < entry["up"] and entry["control"] == {
            "type": "button",
            "code": "left",
        }
        assert jump["result"] == "finished" and jump["bounds"] == [390, 268, 248, 240]
        down, space, right, release = (
            jump[k] for k in ("down", "space_up", "right_up", "release")
        )
        assert jump["keys_down"] == [
            {"type": "key", "code": key, "state": "down"} for key in ("KeyD", "Space")
        ]
        assert space["event"] == {"type": "key", "code": "Space", "state": "up"}
        assert right["event"] == {"type": "key", "code": "KeyD", "state": "up"}
        assert down["seq"] < space["seq"] < right["seq"] < release["seq"]
        assert [ack["emissions"] for ack in (down, space, right, release)] == [
            4,
            2,
            2,
            0,
        ]
        cue = jump["cue_ns"]
        rows = jump["rows"]
        assert int(down["end_ns"]) == cue < int(space["end_ns"]) < int(right["end_ns"])
        assert (
            entry["after"]["timestamp_ns"]
            < rows[0]["ns"]
            < rows[1]["ns"]
            < int(down["start_ns"])
            < int(right["end_ns"])
            < rows[2]["ns"]
        )
        pictures, guest = [], []
        for i, row in enumerate(rows):
            picture = Image.open(BytesIO(get(row["file"]))).convert("RGB")
            assert (
                picture.size == (248, 240)
                and sha256(picture.tobytes()).hexdigest() == row["rgb_sha256"]
            )
            assert row["surface"] == entry["after"]["surface"] and (
                i == 0
                or (
                    rows[i - 1]["ns"] < row["ns"]
                    and rows[i - 1]["frame"] < row["frame"]
                )
            )
            guest.append(corners(picture)[1])
            pictures.append(grey(picture))
        idle = [
            corners(Image.open(BytesIO(tape.extractfile(name).read())))[1]
            for name in sorted(tape.getnames())
            if name.startswith("evidence/idle-") and name.endswith(".png")
        ]
        assert (
            idle
            and all(pos == guest[0] for pos in idle)
            and "evidence/idle.json" not in tape.getnames()
        )

    frames, images = read(HERE / "spectator.tar.xz")
    crops = {
        key: Image.open(BytesIO(data)).crop((390, 188, 638, 428))
        for key, data in images.items()
    }
    arrays = {key: grey(im) for key, im in crops.items()}
    matched = []
    for picture in pictures:
        errors = {
            key: float(np.abs(array - picture).mean()) for key, array in arrays.items()
        }
        key = min(errors, key=errors.get)
        assert errors[key] < 3
        matched.append(key)
    indexes = [
        next(i for i, row in enumerate(frames) if row["picture"] == key)
        for key in matched
    ]
    assert indexes == sorted(indexes)
    spectator = [corners(crops[key])[1] for key in matched]
    assert all(
        max(abs(a - b) for a, b in zip(g, v, strict=True)) <= 1
        for g, v in zip(guest, spectator, strict=True)
    )
    assert guest[0] == spectator[0] and guest[-1] == spectator[-1]
    return dict(
        keys_ms={
            k: round((int(ack["end_ns"]) - cue) / 1e6, 2)
            for k, ack in (("Space", space), ("D", right))
        },
        idle_images=len(idle),
        idle_receipt_complete=False,
        guest=guest,
        spectator=spectator,
        start_xy=guest[0],
        final_xy=guest[-1],
        guest_peak_down_px=max(y for x, y in guest) - guest[0][1],
        spectator_peak_down_px=max(y for x, y in spectator) - spectator[0][1],
        clip_frames=len(frames),
        clip_s=round((frames[-1]["ns"] - frames[0]["ns"]) / 1e9, 3),
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
