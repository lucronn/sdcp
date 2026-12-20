"""Read the encoded board, forecast grids and final counter back from the published film."""

from bisect import bisect_right
from hashlib import sha256
import json
from math import ceil
import subprocess

import numpy as np
from PIL import Image

from movie import HERE, FPS, contents


def decode(path, n):
    raw = subprocess.check_output(
        [
            "ffmpeg",
            "-v",
            "error",
            "-ss",
            f"{n / FPS:.2f}",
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
    return np.frombuffer(raw, dtype=np.uint8).reshape(660, 1080, 3).astype(int)


def compare(image, rect, source):
    x, y, w, h = rect
    source = np.array(source.resize((w, h), Image.Resampling.NEAREST)).astype(int)
    error = np.abs(image[y : y + h, x : x + w] - source)
    assert np.mean(error) < 2.6 and np.percentile(error, 99) < 19


def check(path):
    rows, clicks, pictures, end, result, (i, prediction, next_move, actual) = contents()
    first = rows[0]["ns"]
    times = [(r["ns"] - first) / 1e9 for r in rows]
    boundary = (next_move["ns"] - first) / 1e9
    finish = (result["final_ns"] - first) / 1e9
    frames = ceil((finish + 3 + 2.2) * FPS)
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=width,height,avg_frame_rate,nb_frames",
                "-of",
                "json",
                path,
            ]
        )
    )["streams"][0]
    assert (
        info["width"],
        info["height"],
        info["avg_frame_rate"],
        int(info["nb_frames"]),
    ) == (1080, 660, "20/1", frames)
    samples = []
    for n in (0, 18, 30, 60, 90, 140, 220, frames - 12):
        t = n / FPS
        seconds = min(t, boundary) if t < boundary + 3 else t - 3
        row = rows[max(0, bisect_right(times, seconds) - 1)]
        done = seconds >= finish
        image = decode(path, n)
        compare(image, (38, 146, 444, 444), end if done else pictures[row["image"]])
        grids = []
        for x, state, shown in (
            (
                551,
                prediction["expected"],
                seconds >= (prediction["made_ns"] - first) / 1e9,
            ),
            (805, actual, seconds >= boundary),
        ):
            if shown:
                visible = 0
                for j in range(25):
                    left, top = x + j % 5 * 31, 291 + j // 5 * 31
                    if image[top + 15, left + 15].mean() > 180:
                        visible |= 1 << j
                assert visible == state
                grids.append(visible)
        if done:
            with Image.open(HERE / "fresh-random/status-after.png") as text:
                compare(image, (550, 560, 375, 59), text.convert("RGB"))
        samples.append(
            dict(
                movie_frame=n,
                board_frame=result["final_frame"] if done else row["frame"],
                grids=grids,
                finish_counter=done,
            )
        )
    return dict(
        file=path.name,
        sha256=sha256(path.read_bytes()).hexdigest(),
        frames=frames,
        seconds=frames / FPS,
        example_click=i + 1,
        predicted_changes=prediction["effect"].bit_count(),
        samples=samples,
    )


if __name__ == "__main__":
    print(json.dumps(check(HERE / "fresh-flip.mp4"), indent=2))
