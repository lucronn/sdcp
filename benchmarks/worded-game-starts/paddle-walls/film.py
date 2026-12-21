"""Play all delivered 20 Hz pictures from four matched games at double speed."""

import argparse
from functools import lru_cache
import subprocess

from PIL import Image, ImageDraw, ImageFont

from score import HERE, episode, read


def render(destination):
    study = HERE / "enclosed-paddle"
    results = read(study / "outcomes.json")
    audit = read(HERE / "component-audit.json")
    fonts = HERE.parents[2] / "site/fonts"

    def font(size, bold=False):
        return ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
        )

    title, label, sub, small = font(43, True), font(27, True), font(25), font(21)
    white, muted, accent = "#fff8eb", "#b9ccd0", "#9ae2c3"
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
            for layout, pair in results.items():
                runs = [episode(layout, role, study) for role in ("installed", "trial")]
                stats = [pair["installed"], pair["trial"]]
                contacts = []
                for role in ("installed", "trial"):
                    check = audit[layout][role]
                    absent = {(e["kind"], e["seconds"]) for e in check["absent"]}
                    confirmed = [
                        e
                        for e in pair[role]["events"]
                        if (e["kind"], e["seconds"]) not in absent
                    ]
                    contacts.append(confirmed + check["extra"])
                base = Image.new("RGB", (1280, 720), "#122529")
                ink = ImageDraw.Draw(base)
                ink.text(
                    (38, 14),
                    "Can the paddle get there in time?",
                    font=title,
                    fill=white,
                )
                width, height = stats[0]["viewport"]
                ink.text(
                    (40, 75),
                    f"Court {layout}   /   {width} × {height}   /   Same seed and instructions",
                    font=sub,
                    fill=muted,
                )
                xs = (36, 654)
                for x, heading in zip(xs, ("Installed player", "Revised player")):
                    ink.rounded_rectangle(
                        (x, 125, x + 587, 646), radius=12, fill="#203a3c"
                    )
                    ink.text((x + 20, 134), heading, font=label, fill=white)
                ink.text(
                    (39, 666),
                    "Five-picture return check   /   2× gameplay",
                    font=small,
                    fill=muted,
                )

                @lru_cache(maxsize=70)
                def board(i, key):
                    return (
                        runs[i]
                        .image(key)
                        .crop((276, 45, 749, 455))
                        .resize((463, 401), Image.Resampling.LANCZOS)
                    )

                for frame in range(1, 597):
                    scene = base.copy()
                    ink = ImageDraw.Draw(scene)
                    for i, (x, game, score) in enumerate(zip(xs, runs, stats)):
                        key = game.by_frame.get(frame)
                        if key is None:
                            ink.text(
                                (x + 294, 365),
                                "No delivered picture",
                                anchor="mm",
                                font=label,
                                fill=muted,
                            )
                        else:
                            scene.paste(board(i, key), (x + 62, 180))
                        events = [
                            e
                            for e in contacts[i]
                            if e["evidence"][-1]["frame"] <= frame
                        ]
                        returns = sum(e["kind"] == "return" for e in events)
                        bricks = max(
                            (
                                v["count"]
                                for v in score["bricks"]["increases"]
                                if v["frame"] <= frame
                            ),
                            default=0,
                        )
                        ink.text(
                            (x + 22, 599),
                            f"Returns seen  {returns}     Peak bricks gone  {bricks}",
                            font=label,
                            fill=accent if i else white,
                        )
                    ink.text(
                        (1238, 670),
                        f"Game time   {frame / 20:.2f} s",
                        anchor="rt",
                        font=small,
                        fill=white,
                    )
                    proc.stdin.write(scene.tobytes())
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg did not finish the four-game replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination")
    render(parser.parse_args().destination)
