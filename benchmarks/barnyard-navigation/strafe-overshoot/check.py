"""Measure the crate's outside edge in the original VM crops and check the key receipts."""

from io import BytesIO
from pathlib import Path
from statistics import median
import json
import tarfile

from PIL import Image

HERE = Path(__file__).resolve().parent


def original(archive, filename):
    with archive.extractfile("evidence/" + filename) as source:
        return source.read()


def crate_edge(image):
    pixels = image.convert("RGB").load()

    def rim(x, y):
        return max(abs(a - b) for a, b in zip(pixels[x, y], (100, 101, 108))) <= 6

    edges = [
        next(x for x in range(12, 115) if all(rim(x + dx, y) for dx in range(4)))
        for y in range(139, 153)
    ]
    assert max(edges) - min(edges) <= 1
    return int(median(edges))


def measure(archive, side):
    trial = json.loads(original(archive, f"step-{side}.json"))
    assert trial["bounds"] == [430, 345, 250, 160]
    assert trial["reference_top_left"] == [91, 112]
    rows = trial["rows"]
    assert len(rows) >= 5 and trial["result"] == "returned"
    assert [i for i, row in enumerate(rows) if "key" not in row] == [
        0,
        1,
        len(rows) - 1,
    ]
    assert rows[2]["key"] == {"left": "KeyA", "right": "KeyD"}[side]
    frames = []
    for i, row in enumerate(rows):
        assert row["cursor"] == rows[0]["cursor"] and row["cursor"][1] > 505
        if i:
            prev = rows[i - 1]
            assert (
                prev["frame"] < row["frame"]
                and prev["observed_ns"] < row["observed_ns"]
            )
        if "key" in row:
            assert (
                prev["observed_ns"]
                < row["input_start_ns"]
                < row["input_end_ns"]
                < row["observed_ns"]
            )
            assert row["down"] < row["up"]
        with Image.open(BytesIO(original(archive, row["file"]))) as image:
            assert image.size == (250, 160)
            edge = crate_edge(image)
        frames.append(
            dict(
                file=row["file"],
                frame=row["frame"],
                key=row.get("key"),
                seconds=round((row["observed_ns"] - rows[0]["observed_ns"]) / 1e9, 3),
                crate_x=edge,
                tracker_x=row["x"],
            )
        )
    edge_start, tracker_start = frames[1]["crate_x"], frames[1]["tracker_x"]
    for f in frames:
        f["offset"] = f["crate_x"] - edge_start
        assert abs(f["offset"] - (f["tracker_x"] - tracker_start)) <= 2
    assert frames[0]["offset"] == 0 and abs(frames[-1]["offset"]) <= 1
    return dict(corrections=len(rows) - 4, frames=frames)


def check():
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        return {side: measure(archive, side) for side in ("right", "left")}


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
