"""Render the two registered random-board attempts from their original clocked pictures."""

from bisect import bisect_right
import json
from math import ceil
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import read_run


def track(case):
    rows, pictures, result, _, _, end = read_run(HERE / case)
    start = rows[0]["ns"]
    times = [(r["ns"] - start) / 1e9 for r in rows] + [
        (result["final_ns"] - start) / 1e9
    ]
    clicks = [
        (int(r["input"]["up"]["end_ns"]) - start) / 1e9 for r in rows if "input" in r
    ]
    images = [pictures[r["image"]] for r in rows] + [end]
    return times, images, clicks


def finish_picture():
    original = HERE.parent / "repeat-fixed"
    rows, pictures, _, forecasts, _, _ = read_run(original)
    moves = [r for r in rows if "input" in r]
    winning, extra = moves[-2:]
    (forecast,) = [f for f in forecasts if f["frame"] == winning["frame"]]
    assert len(moves) == 11 and forecast["expected"].bit_count() == 25
    canvas = Image.new("RGB", (744, 465), "#f7f6f0")
    draw = ImageDraw.Draw(canvas)
    title, label = ImageFont.load_default(size=27), ImageFont.load_default(size=18)
    draw.text((18, 12), "Why did the player click again?", font=title, fill="#172a36")
    delta = extra["elapsed_s"] - winning["elapsed_s"]
    for i, (row, words) in enumerate(
        (
            (winning, "Click 10 predicted 25 lit"),
            (extra, f"{delta:.2f} s later, 9 appeared lit"),
        )
    ):
        x = 24 + 365 * i
        draw.text((x, 65), words, font=label, fill="#172a36")
        canvas.paste(
            pictures[row["image"]].resize((260, 260), Image.Resampling.NEAREST), (x, 98)
        )
    draw.text((24, 378), "The game’s own move counter", font=label, fill="#172a36")
    with Image.open(original / "status-after.png") as status:
        canvas.paste(status.convert("RGB"), (24, 407))
    draw.text((389, 378), "The recorded player clicked.", font=label, fill="#172a36")
    draw.text(
        (389, 407), "The trial waited on this picture.", font=label, fill="#007c61"
    )
    canvas.save(HERE / "finish-frame.png")


def render():
    proof = json.loads((HERE / "external.json").read_bytes())
    cases = ("random-learning", "random-guarded")
    for case in cases:
        assert proof["games"][case]["completed"]
    assert (
        proof["same_openings"]["random-learning/random-guarded"][
            "equal_initial_tile_states"
        ]
        == 25
    )
    runs = [track(n) for n in cases]
    ink, muted = "#f5f4ec", "#b8c4ce"
    fonts = {s: ImageFont.load_default(size=s) for s in (17, 21, 26, 35)}
    fps, speed = 20, 2
    length = ceil(max(r[0][-1] for r in runs) / speed * fps) + fps
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            "848x510",
            "-r",
            str(fps),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-threads",
            "1",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(HERE / "same-board.mp4"),
        ],
        stdin=subprocess.PIPE,
    ) as encoder:
        for tick in range(length):
            clock = tick * speed / fps
            frame = Image.new("RGB", (848, 510), "#14212b")
            draw = ImageDraw.Draw(frame)
            draw.text(
                (28, 16), "One board, two puzzle players", font=fonts[35], fill=ink
            )
            draw.text(
                (30, 65),
                "Simon Tatham’s Flip   /   2× playback",
                font=fonts[17],
                fill=muted,
            )
            for pos, ((times, pictures, clicks), label) in enumerate(
                zip(runs, ("Learns by clicking", "Reads the tile diagrams"))
            ):
                x = 32 + pos * 418
                draw.text((x, 111), label, font=fonts[26], fill=ink)
                index = max(0, bisect_right(times, clock) - 1)
                picture = pictures[index].resize((282, 282), Image.Resampling.NEAREST)
                frame.paste(picture, (x, 158))
                count = bisect_right(clicks, clock)
                suffix = " · completed" if clock >= times[-1] else ""
                draw.text(
                    (x, 454),
                    f"{count} click{'s' if count != 1 else ''}{suffix}",
                    font=fonts[21],
                    fill="#9de5be" if suffix else ink,
                )
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The replay encoder failed")


if __name__ == "__main__":
    finish_picture()
    render()
