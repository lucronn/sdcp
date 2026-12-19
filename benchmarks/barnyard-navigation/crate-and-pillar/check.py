"""Re-read the crate and pillar edges and validate the VM's input and frame order."""

from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from statistics import median
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def original(archive, name):
    with archive.extractfile("evidence/" + name) as source:
        return source.read()


def edges(image):
    """Locate the grey crate rim near the floor and the stone column against the sky."""
    pixels = image.load()

    def rim(x, y):
        return max(abs(a - b) for a, b in zip(pixels[x, y], (100, 101, 108))) < 5

    near = [
        next(x for x in range(82, 166) if all(rim(xx, y) for xx in range(x, x + 4)))
        for y in range(139, 153)
    ]
    far = [
        next(x for x in range(88, 131)
             if max(pixels[x - 2, y]) < 130
             and min(pixels[x + 1, y]) > 129 and min(pixels[x + 2, y]) > 129)
        for y in range(39, 63)
    ]
    return int(median(near)), int(median(far))


def measure(archive, name, expected_keys):
    trial = json.loads(original(archive, name + ".json"))
    assert trial["bounds"] == [430, 345, 250, 160]
    frames = trial["rows"]
    assert [row["key"] for row in frames if "key" in row] == expected_keys
    assert len(frames) == (5 if len(expected_keys) == 2 else 3)
    assert all(b["frame"] > a["frame"] and b["observed_ns"] > a["observed_ns"]
               for a, b in zip(frames, frames[1:]))
    result = []
    for i, row in enumerate(frames):
        assert row["cursor"] == frames[0]["cursor"]
        if "key" in row:
            assert frames[i - 1]["observed_ns"] < row["input_start_ns"] < row["input_end_ns"] < row["observed_ns"]
            assert row["down"] < row["up"]
        data = original(archive, row["file"])
        with Image.open(BytesIO(data)) as source:
            assert source.size == (250, 160)
            near, far = edges(source.convert("RGB"))
        result.append(dict(frame=row["frame"], seconds=round((row["observed_ns"] - frames[0]["observed_ns"]) / 1e9, 3),
                           key=row.get("key"), tracked_x=row["x"], crate_x=near, pillar_x=far,
                           picture=sha256(data).hexdigest()))
    assert all(result[0][key] == result[1][key] for key in ("tracked_x", "crate_x", "pillar_x"))
    return dict(outcome=trial["result"], frames=result)


def check():
    with tarfile.open(HERE / "originals.tar.gz", "r:gz") as archive:
        idle = {}
        for name in ("strafe-left", "upper-left"):
            log = json.loads(original(archive, name + ".json"))
            assert len(log["rows"]) == 2 and all("key" not in r for r in log["rows"])
            idle[name] = log["result"]
        return dict(failed_idle_checks=idle, pillar=measure(archive, "pillar-left", ["KeyA"]),
                    right=measure(archive, "crate-right", ["KeyD", "KeyA"]),
                    left=measure(archive, "crate-left", ["KeyA", "KeyD"]))


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
