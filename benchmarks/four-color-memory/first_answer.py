"""Experimental first answer in a game that asks for a sequence of flashing colors."""
from io import BytesIO
import re

from gga.protocol import Action
import numpy as np
from PIL import Image


HUES = {"red": 0, "yellow": 40, "green": 86, "blue": 167}


def thumbnail(jpeg):
    with Image.open(BytesIO(jpeg)) as picture:
        picture.draft("RGB", (100, 100))
        picture.thumbnail((140, 140), Image.Resampling.BILINEAR)
        return np.array(picture.convert("HSV"))


def find_pads(hsv):
    height, width = hsv.shape[:2]
    hue, saturation, value = hsv.astype(np.int16).transpose(2, 0, 1)
    colored = (saturation > 90) & (value > 80)
    margin = height // 6
    colored[:margin] = colored[-margin:] = False
    points = {}
    for name, target in HUES.items():
        delta = abs(hue - target)
        ys, xs = np.where(colored & (np.minimum(delta, 256 - delta) < 23))
        if len(xs) < width * height / 100:
            return {}
        x, y = int(np.median(xs)), int(np.median(ys))
        if not colored[y, x] or min(delta[y, x], 256 - delta[y, x]) >= 23:
            return {}
        points[name] = (x, y)
    return points


class Agent:
    def __init__(self):
        self.pads = {}
        self.range = {}
        self.started = False
        self.answered = False
        self.last_one = None
        self.quiet = None
        self.seen_s = -1.0

    def click(self, name, hsv, info):
        x, y = self.pads[name]
        height, width = hsv.shape[:2]
        return Action("click", {"x": round((x + .5) * info["width"] / width),
                                "y": round((y + .5) * info["height"] / height)})

    def step(self, obs, tools):
        instruction = re.search(r"click (?:the )?(red|yellow|green|blue) pad to (?:begin|start)",
                                obs.info["controls"].lower())
        if self.answered or not instruction:
            return Action("skip", {})
        hsv = None
        for seconds, jpeg in obs.frames:
            if seconds <= self.seen_s:
                continue
            self.seen_s = seconds
            hsv = thumbnail(jpeg)
            if not self.pads:
                self.pads = find_pads(hsv)
            if not self.pads:
                continue
            lit = []
            for name, (x, y) in self.pads.items():
                level = int(np.median(hsv[y-1:y+2, x-1:x+2, 2]))
                low, high = self.range.get(name, (level, level))
                low, high = min(low, level), max(high, level)
                self.range[name] = low, high
                if high - low >= 30 and level > (high + low) / 2:
                    lit.append(name)
            if self.started:
                if len(lit) == 1:
                    self.last_one = lit[0]
                if lit:
                    self.quiet = None
                elif self.quiet is None:
                    self.quiet = seconds
        if not self.pads or hsv is None:
            return Action("skip", {})
        calibrated = all(high - low >= 30 for low, high in self.range.values())
        if not self.started and calibrated and obs.elapsed_s >= 1:
            self.started = True
            return self.click(instruction.group(1), hsv, obs.info)
        if self.started and self.last_one and self.quiet is not None and obs.elapsed_s - self.quiet >= .35:
            self.answered = True
            return self.click(self.last_one, hsv, obs.info)
        return Action("skip", {})
