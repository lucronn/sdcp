"""Compare decoded replay frames with the original game pictures on both sides."""

from hashlib import sha256
import json
import subprocess

import numpy as np

from movie import (
    BOARD_Y,
    BOARD_SIZE,
    COLUMNS,
    FILM,
    FPS,
    ROLES,
    SIZE,
    at,
    comparison,
    shot,
)


def check():
    tapes, start, fault, before, count = comparison()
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
                str(FILM),
            ]
        )
    )["streams"][0]
    assert (info["width"], info["height"]) == SIZE
    assert info["avg_frame_rate"] == f"{FPS}/1" and int(info["nb_frames"]) == count
    indices = sorted(
        {0, before, before + 30 + 8, before + 30 + 24, count // 2, count - 5}
    )
    samples = []
    for n in indices:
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
        decoded = (
            np.frombuffer(raw, dtype=np.uint8).reshape(SIZE[1], SIZE[0], 3).astype(int)
        )
        sample = dict(movie_frame=n)
        for role, x in zip(ROLES, COLUMNS, strict=True):
            _, row, board, counter = shot(tapes[role], at(n, start, fault, before))
            for original, left, top in ((board, x, BOARD_Y), (counter, x, 544)):
                w, h = original.size
                error = np.abs(
                    decoded[top : top + h, left : left + w]
                    - np.asarray(original).astype(int)
                )
                if original is board:
                    # H.264 subsamples chroma across sharp grid lines. Check every cell away from its rim.
                    cell = BOARD_SIZE // 8
                    centers = error.reshape(8, cell, 8, cell, 3)[:, 6:-6, :, 6:-6, :]
                    assert centers.mean(axis=(1, 3, 4)).max() < 4
                    assert error.mean() < 5
                else:
                    assert error.mean() < 3 and np.percentile(error, 95) < 15
            sample[role] = row["image"]
        samples.append(sample)
    return dict(
        file=FILM.name,
        sha256=sha256(FILM.read_bytes()).hexdigest(),
        seconds=count / FPS,
        samples=samples,
    )


if __name__ == "__main__":
    print(json.dumps(check(), indent=2))
