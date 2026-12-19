"""Read a two-tone square grid and learn reversible changes from visible clicks."""
from collections import defaultdict
from statistics import median
import re

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    np = None


def toggle_goal(controls, goal):
    words = (controls + " " + goal).lower()
    if not (re.search(r"\b(?:click|tap)\b.{0,35}\b(?:square|tile|cell)s?\b", controls.lower())
            and re.search(r"\b(?:flips?|toggles?|switches?)\b", words)
            and re.search(r"\b(?:neighbou?rs?|adjacent|surrounding)\b", words)):
        return None
    if re.search(r"\b(?:avoid|never|drag|except|alternating|checkerboard)\b|\bdo not\b", words):
        return None
    on = re.search(r"\blight (?:up )?(?:all|every)\b|\b(?:all|every)\b.{0,38}\b(?:lit|on)\b", goal.lower())
    off = re.search(r"\b(?:all|every)\b.{0,38}\b(?:dark|unlit|off)\b", goal.lower())
    return bool(on) if bool(on) != bool(off) else None


def _border_groups(gray):
    # A line differs from the paint on each side. At crossings the longitudinal
    # line can hide a few samples, so bridge only short holes in the stripe.
    line = np.minimum(np.abs(gray[2:-2] - gray[:-4]), np.abs(gray[2:-2] - gray[4:])) >= 22
    groups = defaultdict(list)
    for pos in np.flatnonzero(line.sum(axis=1) >= 39):
        ink = np.flatnonzero(line[pos])
        for segment in np.split(ink, np.flatnonzero(np.diff(ink) > 6) + 1):
            start, end = int(segment[0]), int(segment[-1])
            if end - start < 45 or len(segment) < .79 * (end - start):
                continue
            nearby = next((key for key in groups if abs(key[0] - start) <= 3 and abs(key[1] - end) <= 3), None)
            groups[nearby or (start, end)].append(int(pos) + 2)
    for ends, points in groups.items():
        bands = np.split(points, np.flatnonzero(np.diff(points) > 3) + 1)
        if not 4 <= len(bands) <= 10:
            continue
        centers = tuple(round(float(b.mean())) for b in bands)
        steps = np.diff(centers)
        if min(steps) >= 14 and max(steps) - min(steps) <= 3:
            yield ends, centers


def _samples(gray, xs, ys):
    # Four flat areas around the central icon vote for the cell's fill.
    left, top = np.array(xs[:-1]), np.array(ys[:-1])
    dx, dy = np.diff(xs), np.diff(ys)
    samples = np.stack([gray[np.ix_(top + (dy * fy // 4), left + (dx * fx // 4))]
                        for fy in (1, 3) for fx in (1, 3)])
    samples.sort(axis=0)
    if np.max(samples[2] - samples[1]) > 22:
        return None
    return ((samples[1] + samples[2]) // 2).ravel()


def _borders_present(gray, xs, ys):
    # Look away from the central marks and check both orientations. A blank
    # page or a shifted board can otherwise look like a completed light grid.
    def fraction(a, lines, spans):
        coords = np.asarray(lines)
        offsets = np.asarray(spans[:-1]) + np.diff(spans) // 4
        stripe = a[np.ix_(coords, offsets)]
        return np.mean(np.minimum(np.abs(stripe - a[np.ix_(coords - 2, offsets)]),
                                  np.abs(stripe - a[np.ix_(coords + 2, offsets)])) >= 16)

    return fraction(gray, ys, xs) >= .7 and fraction(gray.T, xs, ys) >= .7


def _states(values, dark, light):
    if values is None or np.any(np.minimum(np.abs(values - dark), np.abs(values - light)) > 30):
        return None
    return sum(1 << int(i) for i in np.flatnonzero(np.abs(values - light) < np.abs(values - dark)))


def _read_layout(gray):
    horizontal = list(_border_groups(gray))
    if not horizontal:
        return None
    candidates = []
    for (top, bottom), xs in _border_groups(gray.T):
        for (left, right), ys in horizontal:
            if max(abs(left - xs[0]), abs(right - xs[-1]), abs(top - ys[0]), abs(bottom - ys[-1])) > 5:
                continue
            if abs(median(np.diff(xs)) - median(np.diff(ys))) > .15 * median(np.diff(xs)):
                continue
            values = _samples(gray, xs, ys)
            if values is None:
                continue
            ordered = np.sort(values)
            cut = int(np.argmax(np.diff(ordered))) + 1
            if ordered[cut] - ordered[cut - 1] < 55:
                continue
            dark, light = int(np.median(ordered[:cut])), int(np.median(ordered[cut:]))
            if _states(values, dark, light) is not None:
                candidates.append((xs, ys, dark, light))
    return candidates[0] if len(candidates) == 1 else None


def solving_clicks(effects, difference):
    """Find any set of measured moves that produces the requested tile changes."""
    basis = {}
    for cell, effect in effects.items():
        vector, clicks = effect, 1 << cell
        while vector:
            pivot = vector.bit_length() - 1
            if pivot not in basis:
                basis[pivot] = vector, clicks
                break
            old, used = basis[pivot]
            vector ^= old
            clicks ^= used
    answer = 0
    while difference:
        pivot = difference.bit_length() - 1
        if pivot not in basis:
            return None
        vector, used = basis[pivot]
        difference ^= vector
        answer ^= used
    return answer


class TogglePuzzle:
    def __init__(self, want_light):
        self.want_light = want_light
        self.viewport = self.layout = self.seen = self.pending = None
        self.effects = {}
        self.last_frame = -1
        self.acknowledged = False
        self.stable = 0
        self.unknown_frames = 0
        self.failures = 0

    def decide(self, image, obs):
        idle = ("skip", {})
        if np is None:
            return idle
        dims = (obs.info["width"], obs.info["height"], image.size)
        if dims != self.viewport or obs.frame < self.last_frame:
            self.__init__(self.want_light)
            self.viewport = dims
        if self.last_frame == obs.frame:
            return idle
        self.last_frame = obs.frame
        if self.pending is not None:
            receipt = obs.last_action or {}
            source_frame = self.pending[3]
            dated = receipt.get("frame", obs.frame) == obs.frame and obs.frame > source_frame
            if dated and (receipt.get("dropped") or receipt.get("error") or
                          (receipt.get("tool") == "click" and receipt.get("ok") is False)):
                self.pending = None
                self.acknowledged = False
                self.failures += 1
                self.seen, self.stable = None, 0
                return idle
            if dated and receipt.get("ok") is True and receipt.get("tool") == "click":
                self.acknowledged = True
        gray = np.asarray(image.convert("L"), dtype=np.int16)
        self.layout = self.layout or _read_layout(gray)
        if self.layout is None:
            return idle
        xs, ys, dark, light = self.layout
        state = (_states(_samples(gray, xs, ys), dark, light)
                 if _borders_present(gray, xs, ys) else None)
        if state is None:
            self.seen, self.stable = None, 0
            self.unknown_frames += 1
            if self.unknown_frames >= 4:
                self.__init__(self.want_light)
            return idle
        self.unknown_frames = 0
        self.stable = self.stable + 1 if state == self.seen else 1
        self.seen = state
        if self.stable < 2:
            return idle
        columns, rows = len(xs) - 1, len(ys) - 1
        n = columns * rows
        if self.pending is not None:
            before, cell, when, _ = self.pending
            if before == state or not self.acknowledged:
                if obs.elapsed_s - when >= 2.5:
                    self.pending = None
                    self.failures += 1
                return idle
            change = state ^ before
            local = all(abs(i % columns - cell % columns) <= 1 and abs(i // columns - cell // columns) <= 1
                        for i in range(n) if change & (1 << i))
            old = self.effects.get(cell)
            self.pending = None
            if not local or not (change & (1 << cell)) or (old is not None and old != change):
                self.effects.clear()
                self.failures += 1
                return idle
            self.effects[cell] = change
            self.failures = 0
        target = (1 << n) - 1 if self.want_light else 0
        if state == target or self.failures >= 2:
            return idle
        plan = solving_clicks(self.effects, state ^ target)
        if plan:
            cell = (plan & -plan).bit_length() - 1
        else:
            untried = [i for i in range(n) if i not in self.effects]
            if not untried:
                return idle
            cell = min(untried, key=lambda i: ((state ^ target) & (1 << i) == 0, i))
        col, row = cell % columns, cell // columns
        x, y = (xs[col] + xs[col + 1]) / 2, (ys[row] + ys[row + 1]) / 2
        self.pending = state, cell, obs.elapsed_s, obs.frame
        self.acknowledged = False
        return "click", {"x": round(x * dims[0] / image.width), "y": round(y * dims[1] / image.height)}
