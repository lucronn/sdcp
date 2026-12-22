"""Cut three real-time excerpts from the ten-minute practice game."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "multiple-frogs"))
from score import bay_bounds


def render(game, output):
    packets = json.loads((game / "pictures.json").read_bytes())
    frames = {round(t * 20): digest for packet in packets for t, digest in packet["recent"]}
    def picture(frame):
        key = frames[frame]
        data = (game / "pictures" / (key + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == key
        return data

    left, right = bay_bounds(picture(1))[0]
    fonts = HERE.parents[4] / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 31)
    caption = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 24)
    scenes = ((1560, 1620, "The fourth frog lands"),
              (1758, 1796, "At 90 seconds the fifth frog is still crossing"),
              (2523, 2635, "The last open bay is on the left"))
    cmd = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "908x742",
           "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-crf", "19", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg:
        for chapter, (start, end, label) in enumerate(scenes, 1):
            for tick in range(start, end + 1):
                page = Image.new("RGB", (908, 742), "#131c22")
                draw = ImageDraw.Draw(page)
                heading = "Game Over. Four of five bays filled." if tick >= 2613 else label
                draw.text((28, 15), heading, font=title, fill="#f9f7ee")
                with Image.open(BytesIO(picture(tick))) as original:
                    page.paste(original.convert("RGB").crop((8, 8, 860, 610)), (28, 72))
                if chapter == 3:
                    draw.rectangle((28 + left - 8, 75, 28 + right - 8, 119), outline="#ffdf82", width=3)
                draw.text((28, 692), f"Game clock   {tick / 20:.2f} s", font=caption, fill="#edf1ed")
                draw.text((880, 692), f"Excerpt {chapter} of 3  ·  real time",
                          font=caption, fill="#b5c7cb", anchor="ra")
                ffmpeg.stdin.write(page.tobytes())
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.game, args.output)
