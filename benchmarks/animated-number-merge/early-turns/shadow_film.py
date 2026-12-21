"""Illustrate the first eligible early arrow using the original gateway recording."""

import argparse
import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import DIM, canvas, font, video_writer


def render(run, output):
    event = json.loads((HERE / "shadow-first.json").read_bytes())["events"][0]
    with gzip.open(HERE.parent / "recovery/boards.jsonl.gz", "rt") as stream:
        rows = {r["frame"]: r for r in map(json.loads, stream)}
    images = {
        round(seconds * 20): key
        for packet in json.loads((run / "pictures.json").read_bytes())
        for seconds, key in packet["recent"]
    }
    start, mid, end = (event[k] for k in ("prior_frame", "frame", "following_frame"))
    assert (
        images[start] == event["previous_picture"] and images[mid] == event["picture"]
    )
    assert (
        rows[start]["key"] == "ArrowUp"
        and rows[mid]["tool"] == "skip"
        and rows[end]["key"] == "ArrowRight"
    )
    shots = {}
    for frame in range(start, end + 1):
        path = run / "pictures" / (images[frame] + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == images[frame]
        with Image.open(path) as image:
            shots[frame] = image.crop((153, 78, 686, 783)).resize(
                (381, 504), Image.Resampling.LANCZOS
            )
    stages = [
        (
            "Can the player move before the tiles settle?",
            "Original 2048 recording. The player has just pressed Up.",
            "Before the tiles move",
            "The next 600 ms, slowed down",
            start,
            None,
            80,
        ),
        (
            "At 35.0 seconds, the tiles are moving",
            "A new 2 or 4 can land in six squares. All twelve boards call for Right.",
            "35.0 s   •   Replay calculation",
            "35.2 s   •   Live player presses Right",
            mid,
            end,
            100,
        ),
        (
            "The next arrow was clear 200 ms earlier",
            "On two saved games this happened 54 times. All 54 matched the next live arrow.",
            "35.0 s   •   Right was calculable",
            "35.2 s   •   Right was played",
            mid,
            end,
            80,
        ),
    ]
    with video_writer(output) as stream:
        for title, caption, left, right, a, b, count in stages:
            base = canvas(title, caption, left, right)
            for i in range(count):
                page = base.copy()
                current = min(end, start + i // 5) if b is None else b
                page.paste(shots[a], (141, 166))
                page.paste(shots[current], (760, 166))
                ImageDraw.Draw(page).text(
                    (640, 687),
                    "Saved-game timing study  •  First eligible move",
                    font=font(19),
                    fill=DIM,
                    anchor="mm",
                )
                stream.write(page.tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("run", type=Path)
    p.add_argument("output", type=Path)
    render(**vars(p.parse_args()))
