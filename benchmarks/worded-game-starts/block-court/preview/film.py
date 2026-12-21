"""Render both registered 60-second comparisons from the original 20 Hz pictures."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from run_pairs import CASES, HERE

sys.path.insert(0, str(HERE.parent))
from score import Episode, read


def render(destination):
    fonts = HERE.parents[3] / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 39)
    label = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 26)
    detail = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 21)
    ids, result = read(HERE / "identity.json"), read(HERE / "results.json")
    scores = result["games"]
    counters = Image.new("RGB", (850, 440), "#161b21")
    labels = ImageDraw.Draw(counters)
    labels.text(
        (30, 17), "Final counters at 59.8 game seconds", font=title, fill="white"
    )
    for x, text in ((174, "Released player"), (495, "Player with preview")):
        labels.text((x, 89), text, font=label, fill="#f5dda8")
    keys = {
        "ArrowUp": "rotate",
        "ArrowDown": "drop",
        "ArrowRight": "right",
        "ArrowLeft": "left",
    }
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
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for board in CASES:
            roles = ["parent", "trial"]
            runs = [
                Episode(HERE / f"{board}-{role}", ids[role], seconds=60)
                for role in roles
            ]
            stats = [scores[f"{board}-{role}"] for role in roles]
            fork = result["first_different_reply"][board]
            first_center = CASES[board][2][0] // 2
            y = 148 if board == "first" else 293
            labels.text((30, y + 34), board.capitalize(), font=label, fill="white")
            for i, run in enumerate(runs):
                key = run.by_frame[1196]
                with Image.open(BytesIO(run.images[key])) as source:
                    # The unscaled counter pixels are entirely outside the court.
                    hud = source.crop((first_center - 252, 275, first_center - 29, 385))
                    counters.paste(hud.convert("RGB"), (178 + i * 321, y))
            crop = (first_center - 274, 60, first_center + 298, 676)
            base = Image.new("RGB", (1280, 720), "#161b21")
            draw = ImageDraw.Draw(base)
            draw.text(
                (36, 20),
                "Can the next piece help clear more rows?",
                font=title,
                fill="#ffffff",
            )
            draw.text(
                (38, 77),
                f"{board.capitalize()} board   ·   Same seed and controls   ·   2× playback",
                font=detail,
                fill="#bac8d4",
            )
            for x, caption in ((36, "Released player"), (651, "Player with preview")):
                draw.text((x, 125), caption, font=label, fill="#f5dda8")

            @lru_cache(maxsize=60)
            def photo(i, key):
                with Image.open(BytesIO(runs[i].images[key])) as image:
                    return (
                        image.crop(crop)
                        .resize((438, 472), Image.Resampling.LANCZOS)
                        .convert("RGB")
                    )

            for tick in range(2, 1197, 2):
                scene = base.copy()
                draw = ImageDraw.Draw(scene)
                if (
                    fork.get("same_four_pictures")
                    and fork["frame"] <= tick < fork["frame"] + 100
                ):
                    draw.rectangle((35, 72, 1150, 107), fill="#161b21")
                    choices = [
                        keys.get(fork[r][1].get("key"), fork[r][0]) for r in roles
                    ]
                    draw.text(
                        (38, 77),
                        f"At {fork['seconds']:.1f} s the release chose {choices[0]} and "
                        f"the trial chose {choices[1]} on the same four pictures.",
                        font=detail,
                        fill="#f5dda8",
                    )
                for i, x in enumerate((36, 651)):
                    key = runs[i].by_frame.get(tick)
                    if key:
                        scene.paste(photo(i, key), (x + 70, 170))
                    else:
                        draw.text(
                            (x + 60, 390),
                            "No recorded picture",
                            font=detail,
                            fill="#ffffff",
                        )
                    locks = [v for v in stats[i]["locks"] if v["frame"] <= tick]
                    cleared = sum(v["lines"] for v in locks)
                    draw.text(
                        (x, 660),
                        f"{cleared} rows cleared   ·   {len(locks)} pieces landed",
                        font=label,
                        fill="#f3f6f9",
                    )
                draw.text(
                    (1240, 80),
                    f"{tick / 20:.1f} s",
                    font=detail,
                    fill="#bac8d4",
                    anchor="ra",
                )
                proc.stdin.write(scene.tobytes())
            photo.cache_clear()
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed to encode the comparison")
    counters.save(destination.with_name("final-counters.png"))


if __name__ == "__main__":
    render(Path(sys.argv[1]))
