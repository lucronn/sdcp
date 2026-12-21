"""Render two excerpts from the paired three-minute plain-board recordings."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from compare_film import BG, GOLD, MUTED, TEXT, font
from verify_qualification import GATES, HERE, contents, read
from check_games import history


def render(output):
    winner = read(HERE / "results.json")["selection"]["qualifying_candidate"]
    roles = ("single", winner)
    measured = read(GATES / "plain.json")["games"]
    originals = [contents(GATES / f"plain-{role}.tar.xz") for role in roles]
    timeline = [history(game) for game in originals]
    end = min(max(frames) for frames in timeline)
    assert end == 3596
    counts = [
        {entry["frame"]: len(entry["rows"]) for entry in measured[role]["witnesses"]}
        for role in roles
    ]
    events = sorted(counts[0].keys() | counts[1].keys())
    first = next(
        (
            frame
            for frame in events
            if counts[0].get(frame, 0) != counts[1].get(frame, 0)
        ),
        None,
    )
    center = first or next(iter(events), 2)
    start = min(end - 798, max(2, (center - 160) // 2 * 2))
    scenes = [
        (
            tick,
            "First difference in row totals"
            if first
            else "First clear"
            if events
            else "Opening",
        )
        for tick in range(start, start + 400, 2)
    ]
    scenes += [
        (tick, "Final twenty game seconds") for tick in range(end - 398, end + 1, 2)
    ]
    title, caption, label = (
        font("dm-sans-bold.ttf", 38),
        font("dm-sans.ttf", 23),
        font("dm-sans-bold.ttf", 25),
    )
    base = Image.new("RGB", (960, 700), BG)
    draw = ImageDraw.Draw(base)
    draw.text((28, 18), "Back on the original Tetris board", font=title, fill=TEXT)
    draw.text((35, 124), "Released player", font=label, fill=GOLD)
    draw.text((512, 124), "Preview + timing", font=label, fill=GOLD)

    @lru_cache(maxsize=10)
    def image(i, key):
        with Image.open(BytesIO(originals[i]["pictures/" + key + ".jpg"])) as source:
            assert source.size == (800, 760)
            return (
                source.crop((236, 56, 564, 704))
                .resize((248, 490), Image.Resampling.LANCZOS)
                .convert("RGB")
            )

    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x700",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for tick, note in scenes:
            canvas = base.copy()
            draw = ImageDraw.Draw(canvas)
            draw.text((29, 77), note + "   ·   2× playback", font=caption, fill=MUTED)
            draw.text(
                (930, 77), f"{tick / 20:.1f} s", font=caption, fill=MUTED, anchor="ra"
            )
            for i, left in enumerate((33, 508)):
                key = timeline[i][tick]
                canvas.paste(image(i, key), (left + 70, 164))
                rows = sum(n for frame, n in counts[i].items() if frame <= tick)
                draw.text(
                    (left + 70, 665),
                    f"{rows} verified {'row' if rows == 1 else 'rows'}",
                    font=label,
                    fill=TEXT,
                )
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
