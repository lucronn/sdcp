"""Match the two browser replays to original gateway pictures at named game frames."""

import json
import subprocess
from hashlib import sha256
from pathlib import Path

import numpy as np
from PIL import Image

from read_game import HERE, Game


def video(path, games, start, end, sample):
    probe = json.loads(
        subprocess.check_output(
            [
                "ffprobe",
                "-v",
                "error",
                "-select_streams",
                "v:0",
                "-show_entries",
                "stream=width,height,avg_frame_rate,nb_frames",
                "-of",
                "json",
                path,
            ]
        )
    )
    (stream,) = probe["streams"]
    assert (stream["width"], stream["height"], stream["avg_frame_rate"]) == (
        1280,
        720,
        "20/1",
    )
    assert int(stream["nb_frames"]) == end - start + 1 + 20
    cases = [Game(HERE / ("mac-" + tag + ".tar.xz")) for tag in games]
    for frame in sample:
        raw = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                f"{(frame - start) / 20:.2f}",
                "-i",
                path,
                "-frames:v",
                "1",
                "-pix_fmt",
                "rgb24",
                "-f",
                "rawvideo",
                "pipe:1",
            ]
        )
        screen = Image.frombytes("RGB", (1280, 720), raw)
        for case, y in zip(cases, (147, 421), strict=True):
            view = screen.crop((38, y, 896, y + 234)).convert("L")
            original = case.picture(frame).convert("RGB").crop((0, 68, 800, 286))
            expected = original.resize((858, 234), Image.Resampling.LANCZOS).convert(
                "L"
            )
            a, b = np.asarray(view, dtype=int), np.asarray(expected, dtype=int)
            ink = b < 200
            assert ink.sum() > 300 and float(np.abs(a - b)[ink].mean()) < 8, (
                path,
                frame,
                y,
            )
    return dict(
        file=path.name,
        sha256=sha256(path.read_bytes()).hexdigest(),
        seconds=int(stream["nb_frames"]) / 20,
        sampled_game_frames=sample,
    )


if __name__ == "__main__":
    inspected = [
        video(
            HERE / "runner.mp4",
            ("control", "installed"),
            80,
            280,
            [80, 108, 119, 150, 210, 280],
        ),
        video(
            HERE / "earlier-jump.mp4",
            ("endurance", "landing"),
            708,
            1056,
            [708, 748, 760, 780, 782, 785, 920, 1056],
        ),
    ]
    print(json.dumps(inspected, indent=2))
