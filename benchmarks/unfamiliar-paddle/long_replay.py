"""Show the two-minute comparisons at the game's original 20 frames per second."""

from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from check_external import contents

HERE = Path(__file__).resolve().parent


def court(role, axis):
    files = contents(HERE / "longer" / f"{role}-{axis}.tar.xz")
    pictures = {
        round(t * 20): key
        for row in json.loads(files["pictures.json"])
        for t, key in row["recent"]
    }
    return pictures, files


def render(output):
    width, height = 1000, 836
    scores = json.loads((HERE / "extended.json").read_bytes())
    panels = []
    face = ImageFont.load_default(size=22)
    small = ImageFont.load_default(size=18)
    base = Image.new("RGB", (width, height), "#172027")
    pen = ImageDraw.Draw(base)
    for column, (role, name) in enumerate(
        (("baseline", "Installed player"), ("short", "SDCP paddle controller"))
    ):
        x = 16 + column * 498
        pen.text((x, 15), name, font=face, fill="white")
        for game, axis, box, size, top in (
            ("breakout", "a", (160, 0, 640, 320), (480, 320), 52),
            ("pong", "b", (0, 0, 800, 600), (480, 360), 418),
        ):
            ticks, files = court(role, axis)
            result = scores[game][role]
            if axis == "a":
                events = [
                    ("Returns", result["return_times"]),
                    (
                        "Boards cleared",
                        [
                            e["time"]
                            for e in result["board"]["resets"]
                            if e["cause"] == "last brick"
                        ],
                    ),
                ]
            else:
                events = [
                    ("Past player", result["pass_times"]),
                    ("Past opponent", result["far_edge_pass_times"]),
                ]
            panels.append((x, top, box, size, game.title(), ticks, files, events))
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
        f"{width}x{height}",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "3",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    last_tick = max(max(p[5]) for p in panels)
    assert last_tick == 2396
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ff:
        for tick in range(1, last_tick + 1):
            canvas = base.copy()
            draw = ImageDraw.Draw(canvas)
            for x, top, box, size, game, ticks, files, events in panels:
                key = ticks.get(tick)
                if key:
                    with Image.open(BytesIO(files["pictures/" + key + ".jpg"])) as raw:
                        canvas.paste(
                            raw.crop(box).resize(size, Image.Resampling.BILINEAR),
                            (x, top),
                        )
                else:
                    draw.text(
                        (x + 105, top + size[1] // 2),
                        "No picture delivered",
                        font=small,
                        fill="white",
                    )
                stats = "     ".join(
                    f"{label}  {bisect_right(times, tick / 20)}"
                    for label, times in events
                )
                draw.text(
                    (x, top + size[1] + 7),
                    f"{game}     {stats}",
                    font=small,
                    fill="#c5d9d6",
                )
            draw.text(
                (width - 100, 17), f"{tick / 20:.2f} s", font=small, fill="#c5d9d6"
            )
            ff.stdin.write(canvas.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    render(HERE / "two-minutes.mp4")
