"""Render synchronized excerpts from two original 20 Hz practice cameras."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont


FONTS = Path(__file__).resolve().parents[4] / "site/fonts"


class Game:
    def __init__(self, directory, *, arrivals=None):
        self.directory = directory
        packets = json.loads((directory / "pictures.json").read_bytes())
        self.frames = {
            round(t * 20): digest for packet in packets for t, digest in packet["recent"]
        }
        if arrivals is None:
            score = json.loads(directory.with_name(directory.name + "-score.json").read_bytes())
            arrivals = score["arrivals"]
        self.arrivals = [item["finish_frame"] for item in arrivals]

    def picture(self, tick):
        digest = self.frames[tick]
        jpeg = (self.directory / "pictures" / (digest + ".jpg")).read_bytes()
        assert sha256(jpeg).hexdigest() == digest
        with Image.open(BytesIO(jpeg)) as original:
            return original.convert("RGB").crop((8, 8, 860, 610)).resize(
                (568, 402), Image.Resampling.LANCZOS
            )


def render(old, new, output, *, river_edges=None):
    games = [Game(old), Game(new)]
    arrivals = games[1].arrivals
    if river_edges:
        expected = 2 if river_edges == "june" else 3
        if len(arrivals) != expected or games[0].arrivals:
            raise ValueError("The river comparison requires the original arrivals from this course")
        windows = [(1, 39)] + [(arrival - 65, arrival + 19) for arrival in arrivals]
    else:
        if len(arrivals) != 4:
            raise ValueError("This edit follows four separate arrivals")
        windows = [
            (arrivals[0] - 16, arrivals[1] + 14),
            (arrivals[2] - 32, arrivals[2] + 12),
            (arrivals[3] - 40, arrivals[3] + 20),
        ]
    title = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 34)
    label = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 23)
    cmd = [
        "ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
        "-s", "1200x564", "-r", "20", "-i", "-", "-an", "-c:v", "libx264",
        "-threads", "2", "-crf", "19", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for chapter, (start, end) in enumerate(windows, 1):
            heading = "Same traffic. Four frogs home."
            if river_edges:
                heading = ("Logs fill most of the top river lane" if chapter == 1
                           else "Reading the water at both edges gets three frogs home")
                if river_edges == "june":
                    heading = ("Fresh course. Logs cover a different lane." if chapter == 1
                               else "Two frogs home on unseen traffic")
            for tick in range(start, end + 1):
                canvas = Image.new("RGB", (1200, 564), "#131c22")
                draw = ImageDraw.Draw(canvas)
                draw.text((24, 10), heading, font=title, fill="#f9f7ee")
                for game, left, name in zip(games, (24, 608), ("Earlier player", "Revised player")):
                    homes = sum(arrival <= tick for arrival in game.arrivals)
                    draw.text((left, 65), name, font=label, fill="#edf1ed")
                    draw.text((left + 568, 65), f"{homes} / 5 home", font=label,
                              fill="#a2edbd", anchor="ra")
                    canvas.paste(game.picture(tick), (left, 105))
                    if river_edges and chapter == 1:
                        top = 207 if river_edges == "june" else 140
                        draw.rectangle((left + 3, top, left + 564, top + 32), outline="#ffdf82", width=2)
                draw.text((24, 519), f"Game clock   {tick / 20:05.2f} s", font=label, fill="#edf1ed")
                draw.text((1176, 519), f"Excerpt {chapter} of {len(windows)}   ·   real time", font=label,
                          fill="#b5c7cb", anchor="ra")
                encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("old", "new", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--river-edges", nargs="?", const="may", choices=("may", "june"),
                     help="Show the opening river lane and each arrival on this course")
    render(**vars(cli.parse_args()))
