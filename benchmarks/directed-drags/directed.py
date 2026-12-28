"""Resolve one explicitly directed drop from two recent game pictures."""
from functools import lru_cache
from math import ceil, dist
import re

from PIL import Image
from targeting import centers


@lru_cache(maxsize=64)
def requested_pair(controls, goal, color_pattern):
    """Read the ordered pair in one instruction. Never infer order from the board."""
    text = (goal + ". " + controls).casefold()
    if not re.search(r"\b(?:drag|press and hold)\b", text):
        return None
    if re.search(r"\b(?:never|not|no|avoid|unless|except|reverse|swap|either|or|instead|"
                 r"through|via|around|without|before|after|right|middle|secondary|double|"
                 r"keyboard|keys?|shift|ctrl|alternate|repeat|click|don't)\b|n't\b", text):
        return None
    colors = re.findall(color_pattern, text)
    if len(colors) != 2 or colors[0] == colors[1]:
        return None
    item = r"(?:the |a |an )?" + color_pattern + r" [a-z][a-z-]*"
    instruction = (
        r"(?:drag|move|place|pull) " + item + r" (?:onto|into|on|to|over) " + item
        + r"|press and hold " + item + r",? (?:then )?release (?:over|on|in) " + item
    )
    if any(re.fullmatch(instruction, " ".join(line.split())) for line in re.split(r"[.!?\n]", text)):
        return tuple(colors)
    return None


def locate(jpeg, size, colors, hue_mask, component_boxes):
    pair = []
    for color in colors:
        found = centers(jpeg, size, color, hue_mask, component_boxes)
        if len(found) != 1:
            return None
        x, y, diameter = found[0]
        point = round(x), round(y)
        if not (0 <= point[0] < size[0] and 0 <= point[1] < size[1]):
            return None
        pair.append((point, diameter))
    (src, a), (dst, b) = pair
    if dist(src, dst) > (a + b) / 2:
        return src, dst
    return None


def same_pair(first, second):
    return first and second and all(dist(a, b) <= 2 for a, b in zip(first, second))


class DirectedDrag:
    def __init__(self):
        self.attempt = None

    def decide(self, obs, color_pattern, hue_mask, component_boxes):
        info = obs.info
        colors = requested_pair(str(info.get("controls", "")), str(info.get("description", "")), color_pattern)
        if not colors:
            return None

        skip = "skip", {}
        # A skip leaves the organizer's interpolated moves and release intact.
        if obs.held.get("buttons") or obs.program_left_s > 0 or any(step.get("buttons") for step in obs.program):
            return skip
        size = info.get("width"), info.get("height")
        fps, grid = info.get("fps"), info.get("grid_frames")
        if not all(type(n) is int and n > 0 for n in (*size, fps, grid)):
            return skip
        frame = obs.frame if obs.frame is not None else round(obs.elapsed_s * fps)
        previous = next((jpeg for seconds, jpeg in obs.frames[-grid:]
                         if max(0, frame - grid + 1) <= round(seconds * fps) < frame), None)
        if not previous:
            return skip
        try:
            pair = locate(obs.image, size, colors, hue_mask, component_boxes)
            if not pair or same_pair(pair, self.attempt):
                return skip
            prior = locate(previous, size, colors, hue_mask, component_boxes)
        except (OSError, ValueError, Image.DecompressionBombError):
            return skip
        if not same_pair(pair, prior):
            return skip
        # The SDK expands a drag into a press, 20-pixel moves and a release.
        if ceil(dist(*pair) / 20) + 2 > info.get("max_steps", 200):
            return skip
        self.attempt = pair
        (x, y), (x2, y2) = pair
        return "drag", dict(x=x, y=y, x2=x2, y2=y2)
