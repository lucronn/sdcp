"""Render every delivered Breakout picture at its original 20 Hz cadence."""

import argparse
from functools import lru_cache
import subprocess

from PIL import Image, ImageDraw, ImageFont

from contacts import Episode, HERE, measure, read


def render(output):
    identity = read(HERE.parent / "picture-fit/identity.json")["trial"]
    episode = Episode(HERE, identity)
    report = measure(episode)
    if report != read(HERE / "contacts.json")["selected"]:
        raise ValueError("Published encounters differ from the camera evidence")
    if sorted(episode.by_frame) != list(range(1, len(episode.frames) + 1)):
        raise ValueError("The full-speed replay requires contiguous observations")

    fonts = HERE.parents[3] / "site/fonts"

    def font(size, bold=False):
        return ImageFont.truetype(
            str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
        )

    white, muted, green, peach = "#f7f4ec", "#bdc8cf", "#a6e8c6", "#ffbea5"
    title, label, counter, detail = (
        font(51, True),
        font(27, True),
        font(62, True),
        font(25),
    )
    base = Image.new("RGB", (1280, 720), "#13252a")
    ink = ImageDraw.Draw(base)
    ink.text((44, 20), "Can it return the ball?", font=title, fill=white)
    ink.text(
        (44, 662),
        "Breakout   /   Original game pictures at 1× speed",
        font=detail,
        fill=muted,
    )
    ink.text((742, 105), "Paddle returns", font=label, fill=white)
    ink.text((1025, 105), "Misses", font=label, fill=white)
    ink.line((742, 249, 1225, 249), fill="#436066", width=2)
    ink.text((742, 274), "At the paddle", font=label, fill=white)

    @lru_cache(maxsize=64)
    def court(key):
        photo = episode.image(key).crop((275, 43, 749, 458))
        return photo.resize((640, 560), Image.Resampling.LANCZOS)

    command = [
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
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        try:
            for tick, key in sorted(episode.by_frame.items()):
                frame = base.copy()
                frame.paste(court(key), (45, 87))
                ink = ImageDraw.Draw(frame)
                visible = [
                    event
                    for event in report["events"]
                    if event["evidence"][-1]["frame"] <= tick
                ]
                returns = sum(e["kind"] == "return" for e in visible)
                ink.text((742, 150), str(returns), font=counter, fill=green)
                ink.text(
                    (1025, 150), str(len(visible) - returns), font=counter, fill=peach
                )
                if not visible:
                    ink.multiline_text(
                        (742, 334),
                        "A return counts when the ball\ncomes back up over the paddle.",
                        font=detail,
                        fill=muted,
                        spacing=10,
                    )
                for index, event in enumerate(visible):
                    y = 334 + index * 55
                    returned = event["kind"] == "return"
                    ink.text(
                        (742, y), f"{event['seconds']:.2f} s", font=detail, fill=muted
                    )
                    ink.text(
                        (896, y),
                        "Returned" if returned else "Missed",
                        font=label,
                        fill=green if returned else peach,
                    )
                ink.text(
                    (1225, 668),
                    f"Game time   {tick / 20:.2f} s",
                    anchor="rt",
                    font=detail,
                    fill=white,
                )
                encoder.stdin.write(frame.tobytes())
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg did not finish encoding the replay")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output")
    render(parser.parse_args().output)
