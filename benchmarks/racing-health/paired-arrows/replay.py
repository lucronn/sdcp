"""Make a synchronized comparison using three original clips that start on the same pixel."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from measure import HERE, read
from motion import field_bounds

FONTS = HERE.parents[2] / "site/fonts"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def frame_paths(root):
    return {
        round(t * 20): root / "pictures" / (key + ".jpg")
        for row in read(root / "pictures.json")
        for t, key in row["recent"]
    }


def make(root, destination):
    games = read(HERE / "attempts.json")
    attempts = games["timed-direct"]["attempts"]
    modes = ("together", "scheduled", "split")
    examples = [
        next(
            a
            for a in attempts
            if a["mode"] == mode
            and a["orientation"] == "Right+Up"
            and a["status"] == "readable"
            and a["start"] == [128, 232]
        )
        for mode in modes
    ]
    index = frame_paths(root / "timed-direct")
    reverse_index = frame_paths(root / "timed-reverse")
    x0, y0, x1, y1 = field_bounds(index[1])
    scale = (x1 - x0) / 256
    assert (x1 - x0) == (y1 - y0)
    left, top = 92, 201
    crop = (
        x0 + left * scale,
        y0 + top * scale,
        x0 + (left + 76) * scale,
        y0 + (top + 55) * scale,
    )
    modes_text = ("Press both together", "Queue both in one reply", "Send two replies")
    subtitles = ("Right + Up", "Right, then Up", "Right, then wait to send Up")
    ink, muted, bg, accent = "#142d32", "#425c60", "#f5f6f1", "#a2361d"
    examples_hashes = [index[p["frame"]].stem for p in examples]
    assert len(set(examples_hashes)) == 3
    pairs = [
        next(
            a
            for a in games[role]["attempts"]
            if a["mode"] == "together"
            and a["orientation"] == "Right+Up"
            and a["status"] == "readable"
        )
        for role in ("timed-direct", "timed-reverse")
    ]
    assert pairs[0]["start"] == pairs[1]["start"] == [140, 244]

    @lru_cache
    def painted(tick, phase):
        canvas = Image.new("RGB", (1280, 720), bg)
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (42, 30), "Off Line  /  Contest practice", font=font(23, True), fill=muted
        )
        draw.text(
            (40, 68), "Can the car turn a corner faster?", font=font(52, True), fill=ink
        )
        draw.text(
            (42, 145),
            "Same starting pixel. Same target: 12 pixels right and 12 up.",
            font=font(28),
            fill=muted,
        )
        for i, (mode, example) in enumerate(zip(modes, examples)):
            x = 42 + 408 * i
            draw.text((x, 217), modes_text[i], font=font(28, True), fill=ink)
            draw.text((x, 257), subtitles[i], font=font(23), fill=muted)
            with Image.open(index[example["frame"] + tick]) as source:
                shot = (
                    source.convert("RGB")
                    .crop(crop)
                    .resize((380, 275), Image.Resampling.NEAREST)
                )
            canvas.paste(shot, (x, 310))
            # Four short brackets show the target square on the original image.
            cx, cy = x + (140 - left) * 5, 310 + (220 - top) * 5
            for dx in (-1, 1):
                for dy in (-1, 1):
                    ex, ey = cx + dx * 43, cy + dy * 43
                    draw.line(
                        [(ex - dx * 9, ey), (ex, ey), (ex, ey - dy * 9)],
                        fill=accent,
                        width=3,
                    )
            if phase == "result":
                label = (
                    "Moved up only"
                    if mode == "together"
                    else f"Reached target at {example['elapsed_ms']} ms"
                )
            else:
                label = (
                    "First reply sent"
                    if tick == 0
                    else f"{tick * 50} ms since first reply"
                )
            draw.text((x, 605), label, font=font(23, True), fill=ink)
        note = {
            "start": "Corner marks show the target. Each panel uses a separate attempt.",
            "slow": "Slowed down. Each new game picture is 50 milliseconds later.",
            "result": "Both turns covered the same distance. Queuing the second arrow saved 100 ms here.",
        }[phase]
        draw.text((42, 665), note, font=font(24), fill=muted)
        return canvas.tobytes()

    @lru_cache
    def reversed_pair(tick, result):
        canvas = Image.new("RGB", (1280, 720), bg)
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (42, 30),
            "Off Line  /  Reversing the key order",
            font=font(23, True),
            fill=muted,
        )
        draw.text(
            (40, 68), "Which arrow does the game use?", font=font(50, True), fill=ink
        )
        draw.text(
            (42, 145),
            "The game reported both arrows held. The blue square is the car.",
            font=font(28),
            fill=muted,
        )
        box = (x0 + 100 * scale, y0 + 205 * scale, x0 + 190 * scale, y0 + 256 * scale)
        for i, (paths, example) in enumerate(zip((index, reverse_index), pairs)):
            x = 60 + 620 * i
            draw.text(
                (x, 230),
                "Right + Up" if i == 0 else "Up + Right",
                font=font(32, True),
                fill=ink,
            )
            with Image.open(paths[example["frame"] + tick]) as source:
                shot = (
                    source.convert("RGB")
                    .crop(box)
                    .resize((540, 306), Image.Resampling.NEAREST)
                )
            canvas.paste(shot, (x, 295))
            label = (
                ("Moved up" if i == 0 else "Moved right")
                if result
                else f"{tick * 50} ms since first reply"
            )
            draw.text((x, 614), label, font=font(26, True), fill=ink)
        draw.text(
            (42, 672),
            "All 25 readable paired presses followed the last arrow in the list.",
            font=font(24),
            fill=muted,
        )
        return canvas.tobytes()

    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "1280x720",
        "-framerate",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-pix_fmt",
        "yuv420p",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for tick, phase, repeats in (
            [(0, "start", 48)]
            + [(i, "slow", 9) for i in range(11)]
            + [(10, "result", 88)]
        ):
            frame = painted(tick, phase)
            for _ in range(repeats):
                proc.stdin.write(frame)
        for tick, result, repeats in (
            [(0, False, 36)] + [(i, False, 8) for i in range(1, 7)] + [(6, True, 65)]
        ):
            frame = reversed_pair(tick, result)
            for _ in range(repeats):
                proc.stdin.write(frame)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the comparison")
    print("Organizer frames at first request:", [p["frame"] for p in examples])


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "game", type=Path, help="Directory containing both unpacked timed game archives"
    )
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    make(args.game, args.output)
