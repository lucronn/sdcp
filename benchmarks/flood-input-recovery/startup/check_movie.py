"""Read the game picture and both measured bars back from the encoded timeline."""

from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import ImageColor

from movie import (
    BAR_X,
    BAR_W,
    CLAY,
    FILM,
    FPS,
    PIC,
    SIZE,
    TEAL,
    Y,
    length,
    movie_data,
    pos,
    timeline,
)


def check(asset):
    records, sources, images = movie_data(asset)
    nframes = length(records)
    info = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-show_entries",
                "stream=width,height,nb_frames,avg_frame_rate",
                "-of",
                "json",
                str(FILM),
            ]
        )
    )["streams"][0]
    assert (
        (info["width"], info["height"]) == SIZE
        and int(info["nb_frames"]) == nframes
        and info["avg_frame_rate"] == f"{FPS}/1"
    )
    samples = []
    for n in (0, 16, 31, 39, 52, 83, 151, nframes - 5):
        index, elapsed = timeline(n)
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{n / FPS:.2f}",
                "-i",
                str(FILM),
                "-frames:v",
                "1",
                "-f",
                "rawvideo",
                "-pix_fmt",
                "rgb24",
                "pipe:1",
            ]
        )
        frame = (
            np.frombuffer(raw, dtype=np.uint8).reshape(SIZE[1], SIZE[0], 3).astype(int)
        )
        x, y, w, h = PIC
        difference = np.abs(
            frame[y : y + h, x : x + w] - np.asarray(images[sources[index]]).astype(int)
        )
        assert difference.mean() < 4.5
        for bar_y, rec in zip(Y, records, strict=True):
            end = pos(min(elapsed, rec["ms"]))
            boundaries = [
                BAR_X,
                end,
                pos(150),
                *(pos(ms) for pair in rec["full"] for ms in pair),
            ]
            for x in range(BAR_X + 5, BAR_X + BAR_W - 4, 5):
                if min(abs(x - b) for b in boundaries) < 5:
                    continue
                color = (
                    "#dfe3d9"
                    if x > end
                    else CLAY
                    if any(pos(a) <= x <= pos(b) for a, b in rec["full"])
                    else TEAL
                )
                rgb = frame[bar_y + 10, x]
                assert np.max(np.abs(rgb - ImageColor.getrgb(color))) < 15, (
                    n,
                    x,
                    rgb,
                    color,
                )
        samples.append(
            dict(movie_frame=n, game_frame=480 + 4 * index, source=sources[index])
        )
    return dict(
        file=FILM.name,
        sha256=sha256(FILM.read_bytes()).hexdigest(),
        frames=nframes,
        seconds=nframes / FPS,
        samples=samples,
    )


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1])), indent=2))
