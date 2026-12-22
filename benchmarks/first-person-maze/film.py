"""Place matched original organizer pictures side by side."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def font(size):
    return ImageFont.truetype(str(HERE.parents[1] / "site/fonts/dm-sans.ttf"), size)


def observations(path):
    data = json.loads((path / "pictures.json").read_bytes())
    return {round(t * 20): key for packet in data for t, key in packet["recent"]}


def film(originals, output):
    names = ("release-a", "trial-a")
    history = [observations(originals / name) for name in names]
    positions = (18, 526)
    titlefont, label, small = font(26), font(20), font(15)
    timeline = list(range(5, 207))
    with subprocess.Popen(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
                           "-pix_fmt", "rgb24", "-s", "1040x650", "-r", "20", "-i", "-", "-an",
                           "-c:v", "libx264", "-crf", "20", "-pix_fmt", "yuv420p", "-movflags", "+faststart",
                           output], stdin=subprocess.PIPE) as ff:
        for frame in timeline:
            page = Image.new("RGB", (1040, 650), "#17202b")
            draw = ImageDraw.Draw(page)
            draw.text((18, 13), "Two notebooks in the same first-person maze", fill="white", font=titlefont)
            for i, name in enumerate(names):
                x = positions[i]
                draw.text((x, 61), ("Released player", "Wall and floor reader")[i], fill="#c4e2f3", font=label)
                # A missing delivered frame remains visible as a gap.
                key = history[i].get(frame)
                if key:
                    path = originals / name / "pictures" / (key + ".jpg")
                    with Image.open(path) as original:
                        picture = original.crop((200, 80, 800, 680)).resize((490, 490), Image.Resampling.LANCZOS)
                    page.paste(picture, (x, 96))
                else:
                    draw.text((x+18, 320), "No organizer picture", fill="white", font=label)
            draw.text((18, 604), f"Game time {frame/20:4.2f}s", fill="white", font=small)
            msg = ("Same opening" if frame < 50 else "The far wall grows as the trial moves forward"
                   if frame < 148 else "The trial turns at the wall")
            draw.text((268, 604), msg, fill="white", font=small)
            ff.stdin.write(page.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    film(args.originals, args.output)
