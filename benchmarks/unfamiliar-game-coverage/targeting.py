"""Choose an effect-frame click from a short run of observed target positions."""
from functools import lru_cache
from io import BytesIO
from math import hypot
import re

from PIL import Image, ImageChops


@lru_cache(maxsize=64)
def requested_color(controls, goal, color_pattern):
    """Only handle explicit, positive requests with one named target color."""
    text = (goal + ". " + controls).casefold()
    if re.search(r"\b(?:never|not|except|unless|avoid|ignore|drag|swipe|hold|double|"
                 r"secondary|right[- ](?:click|mouse)|sequence|in order|ordered|alternate)\b|n't\b", text):
        return None
    if not re.search(r"\b(?:click|left[- ](?:click|mouse button))\b", controls.casefold()):
        return None
    if len(set(re.findall(color_pattern, text))) != 1:
        return None
    match = re.search(
        r"\b(?:click|shoot|hit|pop|tap|select|catch)\s+(?:on\s+)?"
        r"(?:(?:the|all|only|every|each|a|any|moving|flying)\s+)*"
        + color_pattern + r"\s+(?:(?:moving|flying)\s+)?"
        r"(?:targets?|dots?|balloons?|orbs?|balls?|objects?|enemies|enemy|bubbles?)\b",
        text,
    )
    return match[1] if match else None


def centers(jpeg, size, color, hue_mask, component_boxes):
    """Return compact, filled color regions in original viewport coordinates."""
    if not isinstance(jpeg, bytes) or not jpeg:
        return []
    with Image.open(BytesIO(jpeg)) as frame:
        if frame.size != size:
            return []
        frame.thumbnail((480, 384), Image.Resampling.BILINEAR)
        hsv = frame.convert("HSV")
    width, height = hsv.size
    brightness = hsv.getchannel("V").point([0] * 70 + [255] * 186)
    mask = ImageChops.darker(hue_mask(hsv, color), brightness)
    sx, sy = size[0] / width, size[1] / height
    objects = []
    for left, top, right, bottom in component_boxes(mask):
        w, h = right - left, bottom - top
        if min(w, h) < 4 or not 0.45 <= w / h <= 2.2:
            continue
        if w * h > width * height * .08:
            continue
        if mask.crop((left, top, right, bottom)).histogram()[255] < w * h * .42:
            continue
        objects.append(((left + right) * sx / 2, (top + bottom) * sy / 2, min(w * sx, h * sy)))
        if len(objects) > 16:
            return []
    return objects


def intercept(sightings, times, delay, size):
    """A middle sighting must corroborate the trajectory inferred from the endpoints."""
    first, middle, now = sightings
    span = times[2] - times[0]
    fraction = (times[1] - times[0]) / span
    choices = []
    for x, y, diameter in now:
        allowance = max(2.0, diameter * .15)
        fits = []
        for old_x, old_y, old_diameter in first:
            if abs(diameter - old_diameter) > diameter * .35:
                continue
            dx, dy = x - old_x, y - old_y
            if hypot(dx, dy) > max(size) * .2:
                continue
            mx, my = old_x + dx * fraction, old_y + dy * fraction
            if not any(abs(d - diameter) <= diameter * .35 and hypot(u - mx, v - my) <= allowance
                       for u, v, d in middle):
                continue
            aim_x = round(x + dx * delay / span)
            aim_y = round(y + dy * delay / span)
            if 0 <= aim_x < size[0] and 0 <= aim_y < size[1]:
                fits.append((aim_x, aim_y))
        if len(fits) == 1:
            choices.append((diameter, fits[0]))
    if choices:
        return max(choices)[1]
    return None


def target_action(obs, color_pattern, hue_mask, component_boxes):
    """Use this observation's frames only, including after a reset or a dropped reply."""
    skip = ("skip", {})
    info = obs.info
    color = requested_color(str(info.get("controls", "")), str(info.get("description", "")), color_pattern)
    if color is None or not obs.image or len(obs.frames) < 2:
        return skip
    size = info.get("width"), info.get("height")
    fps, grid = info.get("fps"), info.get("grid_frames")
    if not all(type(value) is int and value > 0 for value in (*size, fps, grid)):
        return skip
    frame = obs.frame if obs.frame is not None else round(obs.elapsed_s * fps)
    recent = {}
    for seconds, jpeg in obs.frames[-4:]:
        index = round(seconds * fps)
        if max(0, frame - grid + 1) <= index < frame:
            recent[index] = jpeg
    if len(recent) < 2:
        return skip
    times = (min(recent), max(recent), frame)
    recent[frame] = obs.image
    # Skip a vanished target before decoding any older view.
    sightings = []
    try:
        for t in reversed(times):
            found = centers(recent[t], size, color, hue_mask, component_boxes)
            if not found:
                return skip
            sightings.append(found)
    except (OSError, ValueError, Image.DecompressionBombError):
        return skip
    point = intercept(sightings[::-1], times, grid, size)
    if point is None:
        return skip
    return "click", {"x": point[0], "y": point[1]}
