"""Follow visible openings in a scrolling flight game with a documented thrust key."""

from dataclasses import dataclass
import re

from PIL import Image, ImageChops


def thrust_key(controls, goal):
    """Require an upward hold binding, a downward release, and an obstacle-flight goal."""
    if not re.search(r"\b(?:fly|pilot|aircraft|plane|bird|glid\w*)\b", goal):
        return None
    if not re.search(r"\b(?:openings?|gaps?|gates?)\b", goal):
        return None
    names = r"(space(?:bar)?|arrow ?up|up arrow|[a-z])"
    key = r"(?:the )?" + names + r"(?: key)?"
    lift = r"(?:climb|rise|ascend|fly (?:up|upward)|(?:upward )?thrust)"
    matched = set()
    releases = set()
    for clause in re.split(r"[.;!\n]", controls):
        if re.search(r"\b(?:not|never|unless)\b|n't\b", clause):
            if re.search(r"\b(?:hold|release|thrust)\b", clause):
                return None
        match = re.search(r"\bhold " + key + r" (?:to |for )" + lift + r"\b", clause)
        if match:
            matched.add(match[1])
        release = re.search(
            r"\brelease(?: (it|the key|"
            + names[1:-1]
            + r"))? to (?:descend|fall|drop|glide down)\b",
            clause,
        )
        if release:
            releases.add(release[1])
    if len(matched) != 1 or not releases:
        return None
    button = matched.pop()
    if releases - {None, "it", "the key", button}:
        return None
    return {
        "space": "Space",
        "spacebar": "Space",
        "arrowup": "ArrowUp",
        "arrow up": "ArrowUp",
        "up arrow": "ArrowUp",
    }.get(button, button)


@dataclass(frozen=True)
class FlightView:
    craft: tuple
    openings: tuple
    center_y: float


def field_bounds(image):
    """Use the shared side margin to find a framed playfield inside a page."""
    width, height = image.size
    background = Image.new("RGB", image.size, image.getpixel((0, height // 2)))
    red, green, blue = ImageChops.difference(image, background).split()
    mask = ImageChops.lighter(red, ImageChops.lighter(green, blue)).point(
        lambda n: 255 if n > 12 else 0
    )
    rows = [
        mask.crop((0, y, width, y + 1)).getbbox()
        for y in (height // 3, height // 2, 2 * height // 3)
    ]
    if (
        all(rows)
        and max(r[0] for r in rows) - min(r[0] for r in rows) <= 3
        and max(r[2] for r in rows) - min(r[2] for r in rows) <= 3
    ):
        left, right = rows[1][0], rows[1][2]
        if width * 0.3 <= right - left < width * 0.95 and 0 < left < right < width:
            for y in range(0, height // 3, 2):
                line = mask.crop((left, y, right, y + 1))
                if line.histogram()[255] >= 0.82 * (right - left):
                    return left, y, right, height
    return 0, round(height * 0.07), width, height


def flight_view(image, boxes, previous_x=None):
    left, top, right, bottom = field_bounds(image)
    width, height = right - left, bottom - top
    rgb = image.crop((left, top, right, bottom)).split()
    high = ImageChops.lighter(rgb[0], ImageChops.lighter(rgb[1], rgb[2]))
    low = ImageChops.darker(rgb[0], ImageChops.darker(rgb[1], rgb[2]))
    bright = high.point(lambda n: 255 if n > 110 else 0)
    color = ImageChops.subtract(high, low).point(lambda n: 255 if n > 60 else 0)
    marks = boxes(ImageChops.darker(bright, color))
    bodies = []
    for l, t, r, b in marks:
        w, h = r - l, b - t
        x = (l + r) / 2 + left
        if (
            width * 0.1 < x - left < width * 0.52
            and width * 0.03 <= w <= width * 0.13
            and 3 <= h <= height * 0.13
            and 0.65 <= w / h <= 3.5
            and (previous_x is None or abs(x - previous_x) < width * 0.05)
        ):
            bodies.append((w * h, (l + left, t + top, r + left, b + top)))
    if not bodies:
        return None
    bodies.sort(reverse=True)
    if len(bodies) > 1 and bodies[1][0] > 0.75 * bodies[0][0]:
        return None
    craft = bodies[0][1]
    pillars = [(l, t, r, b) for l, t, r, b in marks if r - l >= 2 and b - t >= 7]
    openings = []
    for l, t, r, b in pillars:
        if t > 4 or r + left < craft[0] - 2:
            continue
        matched = False
        for l2, t2, r2, b2 in pillars:
            if (
                abs(l - l2) <= 3
                and abs(r - r2) <= 3
                and b2 >= height - 4
                and height * 0.12 <= t2 - b <= height * 0.8
            ):
                matched = True
                openings.append((l + left, r + left, b + top, t2 + top))
        # A tall top pillar can end inside the picture while the lower rim is
        # off-screen. Aim inside the visible clearance and leave a craft-height
        # margin from the bottom of the picture.
        if (
            not matched
            and b >= 0.52 * height
            and height - b >= 2.8 * (craft[3] - craft[1])
        ):
            openings.append((l + left, r + left, top + b, bottom))
    return FlightView(craft, tuple(sorted(openings)), (top + bottom) / 2)


def aim_height(view):
    if not view.openings:
        return view.center_y
    first, *later = view.openings
    high, low = first[2:]
    center = (high + low) / 2
    if not later:
        return center
    target = (later[0][2] + later[0][3]) / 2
    # Pass the first pillar on the side facing the next visible opening.
    # Keep both wings clear of its actual rims even while changing direction.
    margin = min(
        (low - high) / 2,
        max(1.2 * (view.craft[3] - view.craft[1]), 0.17 * (low - high)),
    )
    return max(high + margin, min(low - margin, target))


class ThrustFlight:
    def __init__(self, key):
        self.key = key
        self.last = None

    def decide(self, image, obs, boxes):
        now = obs.elapsed_s
        last = self.last
        if last and not 0 < now - last[0] <= 0.45:
            last = None
        view = flight_view(image, boxes, last[1] if last else None)
        held = self.key in obs.held.get("keys", ())
        if view is None:
            self.last = None
            return ("key_up", {"key": self.key}) if held else ("skip", {})
        l, t, r, b = view.craft
        x, y = (l + r) / 2, (t + b) / 2
        self.last = now, x, y
        if last is None:
            return "skip", {}
        speed = (y - last[2]) / (now - last[0])
        target = aim_height(view)
        # Account for vertical motion continuing briefly after the key changes.
        offset = y + 0.3 * speed - target
        if abs(offset) <= max(2, (b - t) / 5) or (offset > 0) == held:
            return "skip", {}
        return ("key_down" if offset > 0 else "key_up"), {"key": self.key}
