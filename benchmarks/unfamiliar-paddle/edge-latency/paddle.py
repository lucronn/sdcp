"""Track a paddle and an approaching ball from the brief and recent game pictures."""

from dataclasses import dataclass
from math import isfinite
import re

from PIL import Image, ImageChops, ImageFilter

try:
    import numpy as np
except ModuleNotFoundError as error:
    if error.name != "numpy":
        raise
    np = None


def paddle_controls(controls, goal):
    controls = controls.lower()
    text = (controls + " " + goal).lower()
    if not (
        re.search(r"\bpaddles?\b", text)
        and re.search(r"\bballs?\b", text)
        and re.search(r"\b(?:bounce|return|defend|keep|hit)\b", text)
    ):
        return None
    if "arrow" in controls and all(re.search(rf"\b{k}\b", controls) for k in ("up", "down")):
        if re.search(r"\b(?:on|at|the|your) (?:the )?right\b|\bright paddle\b", text):
            return "right", ("ArrowUp", "ArrowDown")
        if re.search(r"\b(?:on|at|the|your) (?:the )?left\b|\bleft paddle\b", text):
            return "left", ("ArrowUp", "ArrowDown")
    if "arrow" in controls and all(re.search(rf"\b{k}\b", controls) for k in ("left", "right")):
        for side in ("bottom", "top"):
            if re.search(rf"\b{side}\b", text):
                return side, ("ArrowLeft", "ArrowRight")
    for clause in re.split(r"[.;\n]", controls):
        pointer = re.search(
            r"\b(?:move|position) (?:the |your )?(?:mouse|pointer|cursor)\b"
            r"[^,!?]*?\bto (?:position|move|place|align) (?:the |your )?(?:\w+ ){0,2}paddle\b"
            r"|\bpaddle (?:follows|tracks) (?:the |your )?(?:mouse|pointer|cursor)\b", clause
        )
        if not pointer or "paddle" not in clause or re.search(
            r"\b(?:not|never|drag|hold|click|relative|speed|velocity)\b", clause
        ):
            continue
        sides = set(re.findall(r"\b(?:bottom|top)\b", clause))
        if not sides:
            sides = set(re.findall(r"\b(left|right)[ -](?:side|edge|paddle)\b", clause))
        if len(sides) == 1:
            return sides.pop(), ()
    return None


@dataclass(frozen=True)
class Shape:
    x: float
    y: float
    width: int
    height: int


EDGE_THRESHOLD = 35
EDGE = [255 if c >= EDGE_THRESHOLD else 0 for c in range(256)]


def court_outline(gray):
    if np is None or not all(gray.size):
        high = gray.filter(ImageFilter.MaxFilter(3))
        low = gray.filter(ImageFilter.MinFilter(3))
        return ImageChops.subtract(high, low).point(EDGE)

    # A 3×3 extremum is the extremum of three column extrema.
    pixels = np.pad(np.asarray(gray), 1, mode="edge")
    above, center, below = pixels[:-2], pixels[1:-1], pixels[2:]
    high = np.maximum(np.maximum(above, center), below)
    low = np.minimum(np.minimum(above, center), below)
    high = np.maximum(np.maximum(high[:, :-2], high[:, 1:-1]), high[:, 2:])
    low = np.minimum(np.minimum(low[:, :-2], low[:, 1:-1]), low[:, 2:])
    return Image.fromarray(((high - low) >= EDGE_THRESHOLD).astype(np.uint8) * 255)


def court_picture(jpeg, side, thumbnail, boxes):
    gray = thumbnail(jpeg, 400).convert("L")
    if side in ("left", "right"):
        gray = gray.transpose(Image.Transpose.TRANSPOSE)
    if side in ("left", "top"):
        gray = gray.transpose(Image.Transpose.FLIP_TOP_BOTTOM)
    outline = court_outline(gray)
    paddles, balls = [], []
    scale = min(gray.size)
    for l, t, r, b in boxes(outline):
        width, height = r - l, b - t
        feature = Shape((l + r - 1) / 2, (t + b - 1) / 2, width, height)
        if (
            width >= max(12, 0.035 * gray.width)
            and width < 0.40 * gray.width
            and 2 <= height <= 0.075 * scale
            and width >= 3.1 * height
        ):
            paddles.append(feature)
        if (
            3 <= min(width, height)
            and max(width, height) <= 0.08 * scale
            and 0.64 <= width / height <= 1.57
        ):
            balls.append(feature)
    guard = max(paddles, key=lambda p: p.y, default=None)
    return gray, guard, balls


def pointer_coordinates(side, target, paddle_y, size, viewport):
    """Undo the court transforms and map thumbnail pixel centers into the viewport."""
    width, height = viewport
    if not all(isinstance(n, int) and n > 0 for n in viewport):
        return None
    x = (target + 0.5) / size[0]
    y = (paddle_y + 0.5) / size[1]
    if side in ("top", "left"):
        y = 1 - y
    if side in ("left", "right"):
        x, y = y, x
    return {"x": min(width - 1, max(0, int(x * width))),
            "y": min(height - 1, max(0, int(y * height)))}


def moving_ball(old, new, paddle, size):
    # Stationary dots, printed text and the dashed centre line cannot establish velocity.
    def moving(objects, other):
        return [
            p
            for p in objects
            if p.y < paddle.y + paddle.height
            and all(abs(p.x - q.x) > 1.2 or abs(p.y - q.y) > 1.2 for q in other)
        ]

    pairs = []
    for a in moving(old, new):
        for b in moving(new, old):
            dx, dy = b.x - a.x, b.y - a.y
            if (
                dy > 1
                and abs(dx) <= 0.25 * size[0]
                and dy <= 0.25 * size[1]
                and 0.72 <= b.width / a.width <= 1.38
                and 0.72 <= b.height / a.height <= 1.38
            ):
                pairs.append((a, b))
    return pairs[0] if len(pairs) == 1 else None


def side_limits(gray, guard):
    # Read the court background on the ball side of the paddle. Blank page margins
    # can be inside the JPEG, and short gaps can be a ball or a painted centre line.
    x = round(guard.x)
    row = max(0, round(guard.y - guard.height - 4))
    values = gray.crop((0, row, gray.width, row + 1)).tobytes()
    sample = sorted(values[max(0, x - 2) : x + 3])
    paper = sample[len(sample) // 2]
    gap = max(4, round(guard.width * 0.34))

    def limit(direction):
        mismatches = 0
        for i in range(x, gray.width if direction > 0 else -1, direction):
            mismatches = mismatches + 1 if abs(values[i] - paper) > 8 else 0
            if mismatches >= gap:
                return i - direction * gap
        return gray.width - 1 if direction > 0 else 0

    return limit(-1), limit(1)


class PaddlePlayer:
    def __init__(self, binding):
        self.side, self.keys = binding
        self.pulse = None
        self.speed = None

    def decide(self, obs, thumbnail, boxes):
        held = set((getattr(obs, "held", None) or {}).get("keys") or ())
        idle = (
            ("wait", {"release_inputs": True, "duration_ms": 1})
            if held.intersection(self.keys)
            else ("skip", {})
        )
        history = [
            (t, pic)
            for t, pic in (getattr(obs, "frames", None) or ())
            if 0.035 <= obs.elapsed_s - t <= 0.17 and pic != obs.image
        ]
        if not history:
            self.pulse = None
            return idle
        stamp, previous = min(
            history, key=lambda entry: abs(obs.elapsed_s - entry[0] - 0.10)
        )
        gray, guard, balls = court_picture(obs.image, self.side, thumbnail, boxes)
        old_gray, old_guard, old_balls = court_picture(
            previous, self.side, thumbnail, boxes
        )
        if (
            guard is None
            or old_guard is None
            or gray.size != old_gray.size
            or abs(guard.y - old_guard.y) > 2
            or abs(guard.width - old_guard.width) > 3
        ):
            self.pulse = None
            return idle
        if self.pulse:
            center, direction, seconds, frame = self.pulse
            receipt = obs.last_action or {}
            moved = direction * (guard.x - center)
            if (
                receipt.get("ok")
                and receipt.get("tool") == "hold_keys"
                and not receipt.get("dropped")
                and frame < obs.frame
                and 1.5 <= moved <= guard.width * 4
            ):
                measured = moved / seconds
                self.speed = (
                    measured if self.speed is None else 0.5 * (self.speed + measured)
                )
            self.pulse = None
        pair = moving_ball(old_balls, balls, guard, gray.size)
        if not pair:
            return idle
        a, b = pair
        dy = b.y - a.y
        remaining = guard.y - guard.height / 2 - b.y - b.height / 2
        if remaining <= 0:
            return idle
        left, right = side_limits(gray, guard)
        left += b.width / 2
        right -= b.width / 2
        if right - left <= guard.width or not left <= b.x <= right:
            return idle
        # Reflect the measured flight between the visible side boundaries.
        travel = b.x + (b.x - a.x) * remaining / dy - left
        span = right - left
        target = left + span - abs(travel % (2 * span) - span)
        if not self.keys:
            margin = max(0, (guard.width - b.width) / 2)
            target = min(right - margin, max(left + margin, target))
        error = target - guard.x
        if abs(error) <= 0.22 * guard.width:
            return idle
        if not self.keys:
            held_inputs = getattr(obs, "held", None) or {}
            if held_inputs.get("buttons"):
                return idle
            viewport = obs.info.get("width"), obs.info.get("height")
            position = pointer_coordinates(self.side, target, guard.y, gray.size, viewport)
            if position is None:
                return idle
            receipt = obs.last_action or {}
            # The JPEG can predate an accepted move. Recheck on the next turn.
            if (receipt.get("tool") == "move" and receipt.get("ok")
                    and not receipt.get("dropped") and not receipt.get("replaced")
                    and list(held_inputs.get("pointer") or ()) == [position["x"], position["y"]]):
                return idle
            return "move", position
        seconds = (obs.elapsed_s - stamp) * remaining / dy
        fps = obs.info.get("fps") or 20
        if not isfinite(seconds) or seconds <= 0 or fps <= 0:
            return idle
        speed = self.speed or guard.width * 5
        # Leave one frame for the scheduled key release before the next decision.
        grid = obs.info.get("grid_frames") or 4
        frames = max(1, min(grid - 1, round(abs(error) / speed * fps)))
        duration = round(frames * 1000 / fps)
        direction = 1 if error > 0 else -1
        self.pulse = guard.x, direction, duration / 1000, obs.frame
        return "hold_keys", {
            "keys": [self.keys[direction > 0]],
            "duration_ms": duration,
        }
