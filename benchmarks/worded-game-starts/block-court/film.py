"""Play the two notebooks' actual court pictures twice as fast as the contest clock."""

from functools import lru_cache
from io import BytesIO
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps
from score import HERE, Episode, read


def font(size, bold=False):
    path = (
        HERE.parents[2] / "site/fonts" / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")
    )
    return ImageFont.truetype(str(path), size)


def render(destination):
    scores = read(HERE / "outcomes.json")
    ids = read(HERE / "identity.json")
    challenger = read(HERE / "picture-fit/identity.json")["trial"]
    command = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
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
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    ink, muted, accent = "#f2f4f7", "#bbcad8", "#ffdb9e"
    title, label, caption, small = font(41, True), font(24, True), font(23), font(18)
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        try:
            for layout in ("A", "B", "C", "D"):
                camera = read(HERE / "cameras.json")[layout]
                left, top, pitch = camera["first_center_and_pitch"]
                bounds = (
                    left - 9 * pitch,
                    top - pitch // 2 - 3,
                    left + 10 * pitch - pitch // 2 + 12,
                    top + 20 * pitch - pitch // 2 + 3,
                )
                control = (
                    HERE.parent / "blocks-trial"
                    if layout == "A"
                    else HERE / (layout + "-start-only")
                )
                runs = [
                    Episode(control, ids["start_only"]),
                    Episode(HERE / "picture-fit" / (layout + "-trial"), challenger),
                ]
                stats = [scores[layout + "-" + name] for name in ("start-only", "fit")]
                base = Image.new("RGB", (1280, 720), "#142131")
                draw = ImageDraw.Draw(base)
                draw.text(
                    (43, 21),
                    "Can it steer the next Tetris piece?",
                    font=title,
                    fill=ink,
                )
                name = {
                    "A": "Original board",
                    "B": "Narrower board",
                    "C": "Third board",
                    "D": "Independent fourth board",
                }[layout]
                w, h = camera["viewport"]
                draw.text(
                    (45, 78),
                    f"{name}   ·   {w} × {h}   ·   Same seed and instructions for both players",
                    font=caption,
                    fill=muted,
                )
                xs = (37, 658)
                for x, text in zip(
                    xs,
                    ("Start key only", "Revised player"),
                    strict=True,
                ):
                    draw.rounded_rectangle(
                        (x, 134, x + 585, 644), radius=15, fill="#233447"
                    )
                    draw.text((x + 19, 147), text, fill=ink, font=label)
                draw.text(
                    (43, 670),
                    "Original game pictures   ·   2× playback",
                    font=small,
                    fill=muted,
                )

                @lru_cache(maxsize=90)
                def board(i, key):
                    with Image.open(BytesIO(runs[i].images[key])) as photo:
                        return ImageOps.contain(
                            photo.crop(bounds), (540, 393), Image.Resampling.LANCZOS
                        )

                for tick in range(2, 597, 2):
                    scene = base.copy()
                    draw = ImageDraw.Draw(scene)
                    for i, (x, run, stat) in enumerate(
                        zip(xs, runs, stats, strict=True)
                    ):
                        key = run.by_frame.get(tick)
                        if key:
                            im = board(i, key)
                            scene.paste(im, (x + (585 - im.width) // 2, 198))
                        else:
                            draw.text(
                                (x + 292, 393),
                                "No recorded picture",
                                anchor="mm",
                                font=small,
                                fill=muted,
                            )
                        confirmed = [v for v in stat["locks"] if v["frame"] <= tick]
                        lines = sum(v["lines"] for v in confirmed)
                        draw.text(
                            (x + 19, 604),
                            f"Pieces landed  {len(confirmed)}     Rows cleared  {lines}",
                            font=small,
                            fill=accent,
                        )
                    draw.text(
                        (1235, 670),
                        f"Game time  {tick / 20:.1f} s",
                        anchor="ra",
                        font=small,
                        fill=muted,
                    )
                    proc.stdin.write(scene.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    render(HERE / "steering-the-next-piece.mp4")
