"""Read the original game pictures and draw the scouting study films."""

from functools import lru_cache
import json
from pathlib import Path

from PIL import Image, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / "site/fonts"
FPS = 10
SIZE = (1280, 720)
INK, DIM, PAPER = "#eff3f4", "#aac0c5", "#122329"
COLORS = ("#ffdb84", "#87e8dd")


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def read(path):
    return json.loads(path.read_bytes())


class Run:
    def __init__(self, folder, result):
        self.folder = folder
        self.result = result
        packets = read(folder / "pictures.json")
        self.frames = {round(time * 20): key for packet in packets for time, key in packet["recent"]}

    def picture(self, tick):
        with Image.open(self.folder / "pictures" / (self.frames[tick] + ".jpg")) as image:
            return image.convert("RGB")
