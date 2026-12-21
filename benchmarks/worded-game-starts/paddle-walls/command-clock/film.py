"""Play the three matched game cameras on D and E at twice game speed."""

import argparse
from functools import lru_cache
import subprocess

from PIL import Image, ImageDraw, ImageFont

from compare import HERE, ROLES, game, read


def render(destination):
    results = read(HERE / "outcomes.json")
    fonts = HERE.parents[3] / "site/fonts"

    def font(size, bold=False):
        return ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
        )

    title, heading, stat, small = (
        font(40, True),
        font(27, True),
        font(24, True),
        font(21),
    )
    white, ink, green = "#fff8ee", "#c0d4d7", "#a3eaca"
    labels = ("Installed player", "Previous research", "Revised timing")
    cmd = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "40",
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for layout, subtitle in (
                ("D", "Widest previous court"),
                ("E", "Fresh court"),
            ):
                games = [game(layout, role) for role in ROLES]
                scores = [results[layout]["players"][role] for role in ROLES]
                base = Image.new("RGB", (1280, 720), "#122529")
                draw = ImageDraw.Draw(base)
                draw.text(
                    (29, 17),
                    "Can the paddle make up one lost move?",
                    font=title,
                    fill=white,
                )
                draw.text(
                    (30, 77),
                    f"{subtitle}   /   {games[0].viewport[0]} × 768   /   Same opening and clock",
                    font=small,
                    fill=ink,
                )
                xs = (25, 443, 861)
                for x, label in zip(xs, labels):
                    draw.rounded_rectangle(
                        (x, 132, x + 394, 615), radius=10, fill="#203a3c"
                    )
                    draw.text((x + 14, 146), label, font=heading, fill=white)
                draw.text(
                    (30, 650),
                    "Returns use the original five-picture test.   /   2× gameplay",
                    font=small,
                    fill=ink,
                )

                @lru_cache(maxsize=70)
                def board(i, key):
                    return (
                        games[i]
                        .image(key)
                        .crop((276, 45, 749, 455))
                        .resize((360, 312), Image.Resampling.LANCZOS)
                    )

                for frame in range(1, 597):
                    scene = base.copy()
                    draw = ImageDraw.Draw(scene)
                    for i, (x, episode, score) in enumerate(zip(xs, games, scores)):
                        key = episode.by_frame.get(frame)
                        if key:
                            scene.paste(board(i, key), (x + 17, 199))
                        else:
                            draw.text(
                                (x + 197, 340),
                                "No delivered picture",
                                anchor="mm",
                                font=small,
                                fill=ink,
                            )
                        returns = sum(
                            v["kind"] == "return"
                            and v["evidence"][-1]["frame"] <= frame
                            for v in score["events"]
                        )
                        peak = max(
                            (
                                v["count"]
                                for v in score["bricks"]["increases"]
                                if v["frame"] <= frame
                            ),
                            default=0,
                        )
                        color = green if i == 2 else white
                        draw.text(
                            (x + 18, 535), f"Returns   {returns}", font=stat, fill=color
                        )
                        draw.text(
                            (x + 18, 571),
                            f"Peak bricks gone   {peak}",
                            font=stat,
                            fill=color,
                        )
                    draw.text(
                        (1250, 650),
                        f"Game time   {frame / 20:.2f} s",
                        font=small,
                        fill=white,
                        anchor="rt",
                    )
                    proc.stdin.write(scene.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    render(parser.parse_args().destination)
