"""Match decoded maze tiles and both cache bars to the original rows and native receipts."""

from bisect import bisect_right
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import ImageColor

from movie import (
    HERE,
    FLOOR,
    WALL,
    BATTERY,
    FLOWER,
    STAIR,
    PLAYER,
    ORANGE,
    GREEN,
    state,
)


def rgb(color):
    return np.array(ImageColor.getrgb(color))


def verify(path):
    stream = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,nb_frames,avg_frame_rate",
                "-of",
                "json",
                path,
            ]
        )
    )["streams"][0]
    assert (
        stream["width"],
        stream["height"],
        int(stream["nb_frames"]),
        stream["avg_frame_rate"],
    ) == (1280, 720, 276, "20/1")
    rows, frames, misses, values = state()
    palette = {"#": WALL, "@": PLAYER, "f": FLOWER, "b": BATTERY, ">": STAIR}
    checks = []
    for n in (0, 39, 83, 125, 169, 205, 239, 264):
        frame = round(frames[0] + (8000 - frames[0]) * min(n, 239) / 239)
        row = rows[bisect_right(frames, frame) - 1]
        j = bisect_right(misses, frame) - 1
        counts = [v["samples"][j][2] if j >= 0 else 0 for v in values]
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{n / 20:.2f}",
                "-i",
                path,
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "pipe:1",
            ]
        )
        image = np.frombuffer(raw, dtype=np.uint8).reshape(720, 1280, 3).astype(int)
        tiles = image[275 : 275 + 340 : 17, 53 : 53 + 510 : 17].reshape(600, 3)
        expected = np.stack([rgb(palette.get(c, FLOOR)) for c in row["maze_tiles"]])
        assert np.max(np.abs(tiles - expected)) <= 22, (n, row["frame"])
        for index, (count, color) in enumerate(
            zip(counts, (ORANGE, GREEN), strict=True)
        ):
            expected_end = 620 + round(578 * count / max(1, values[0]["evictions"]))
            for x in range(629, 1192, 10):
                if abs(x - expected_end) < 7:
                    continue
                target = rgb(color if x < expected_end else "#dedfd4")
                assert np.max(np.abs(image[344 + 119 * index, x] - target)) <= 20, (
                    n,
                    count,
                    x,
                )
        checks.append(dict(movie_frame=n, board_frame=row["frame"], retired=counts))
    return dict(
        file=path.name,
        sha256=sha256(path.read_bytes()).hexdigest(),
        frames=276,
        seconds=13.8,
        samples=checks,
    )


if __name__ == "__main__":
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "room-memory.mp4"
    print(json.dumps(verify(path), indent=2))
