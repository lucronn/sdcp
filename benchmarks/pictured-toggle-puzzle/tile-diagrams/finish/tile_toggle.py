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
    split_lines = []
    for pos in np.flatnonzero(line.sum(axis=1) >= 39):
        ink = np.flatnonzero(line[pos])
        segments = np.split(ink, np.flatnonzero(np.diff(ink) > 6) + 1)
        for left, right in zip(segments, segments[1:]):
            start, end = int(left[0]), int(right[-1])
            span = end - start + 1
            gap = int(right[0]) - int(left[-1]) - 1
            if (min(len(left), len(right)) >= .12 * span
                    and len(left) + len(right) >= .85 * span and gap <= .08 * span):
                split_lines.append((start, end, int(pos) + 2))
        for segment in segments:
            start, end = int(segment[0]), int(segment[-1])
            if end - start < 45 or len(segment) < .79 * (end - start):
                continue
            nearby = next((key for key in groups if abs(key[0] - start) <= 3 and abs(key[1] - end) <= 3), None)
            groups[nearby or (start, end)].append(int(pos) + 2)
    for ends, points in groups.items():
        # A pointer can cover one end of an interior border. Its other end and
        # most of the stripe must still line up with the complete borders.
        start, end = ends
        interior = set(points)
        # Complete neighboring stripes supply the endpoints. Both pieces of an
        # interrupted line must be visible on the same image row or column.
        for first, last, position in split_lines:
            if (points[0] < position < points[-1] and
                    abs(first - start) <= 3 and abs(last - end) <= 3):
                interior.add(position)
        for (short_start, short_end), measured in groups.items():
            if (short_start < start-3 or short_end > end+3 or
                    short_end-short_start < (end-start)*.70 or
                    min(abs(short_start-start), abs(short_end-end)) > 3):
                continue
            interior.update(pos for pos in measured if points[0] < pos < points[-1])
        observed = sorted(interior)
        bands = np.split(observed, np.flatnonzero(np.diff(observed) > 3) + 1)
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


def _center_span(line, center):
    """Find the contiguous ink through the middle of the filled square."""
    lo = hi = center
    while lo > 0 and line[lo - 1]:
        lo -= 1
    while hi + 1 < len(line) and line[hi + 1]:
        hi += 1
    return lo, hi


def _pictured_offsets(cell, background):
    cy, cx = (n // 2 for n in cell.shape)
    ink = int(np.median(cell[cy - 1:cy + 2, cx - 1:cx + 2]))
    if abs(ink - background) < 45:
        return None
    ink_error = np.abs(cell - ink)
    bg_error = np.abs(cell - background)
    painted = ink_error < bg_error
    left, right = _center_span(painted[cy], cx)
    top, bottom = _center_span(painted[:, cx], cy)
    pitch = right - left
    if (not 4 <= pitch == bottom - top or abs(left + right - 2 * cx) > 2
            or abs(top + bottom - 2 * cy) > 2):
        return None
    x0, y0 = left - pitch - 1, top - pitch - 1
    side = 3 * pitch + 3
    if min(x0, y0) < 0 or x0 + side > cell.shape[1] or y0 + side > cell.shape[0]:
        return None
    window = np.s_[y0:y0 + side, x0:x0 + side]
    marked = painted[window]
    expected = np.zeros_like(marked)
    expected[pitch + 1:2 * pitch + 2, pitch + 1:2 * pitch + 2] = True
    offsets = [(0, 0)]
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            if dx == dy == 0:
                continue
            x, y = 1 + (dx + 1) * pitch, 1 + (dy + 1) * pitch
            # Every neighbor has an outward edge that no other square supplies.
            if dy:
                edge = marked[y + (pitch if dy > 0 else 0), x + 1:x + pitch]
            else:
                edge = marked[y + 1:y + pitch, x + (pitch if dx > 0 else 0)]
            if not edge.all():
                continue
            offsets.append((dx, dy))
            expected[y, x:x + pitch + 1] = expected[y + pitch, x:x + pitch + 1] = True
            expected[y:y + pitch + 1, x] = expected[y:y + pitch + 1, x + pitch] = True
    if not np.array_equal(marked, expected):
        return None
    if np.any(np.where(expected, ink_error[window], bg_error[window]) > 30):
        return None
    return offsets


def pictured_effects(gray, layout, state):
    xs, ys, dark, light = layout
    columns, rows = len(xs) - 1, len(ys) - 1
    effects = {}
    for row in range(rows):
        for col in range(columns):
            index = row * columns + col
            cell = gray[ys[row]:ys[row + 1], xs[col]:xs[col + 1]]
            offsets = _pictured_offsets(cell, light if state & (1 << index) else dark)
            if offsets and all(0 <= col + dx < columns and 0 <= row + dy < rows for dx, dy in offsets):
                effects[index] = sum(1 << ((row + dy) * columns + col + dx) for dx, dy in offsets)
    return effects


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
        self.previous_diagrams = {}
        self.diagram_examples = set()
        self.rejected_diagrams = False
        self.pending_diagram = None
        self.forecast = None
        self.finish_until = 0.0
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
                self.finish_until = 0.0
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
            self.previous_diagrams = {}
            self.seen, self.stable = None, 0
            self.unknown_frames += 1
            recent_click = (self.pending is not None and self.acknowledged
                            and obs.elapsed_s - self.pending[2] < 2.5)
            if self.unknown_frames >= 4 and not recent_click and obs.elapsed_s >= self.finish_until:
                self.__init__(self.want_light)
            return idle
        if self.unknown_frames >= 4 and self.pending is not None and obs.elapsed_s - self.pending[2] >= 2.5:
            self.__init__(self.want_light)
            return idle
        self.unknown_frames = 0
        diagrams = {} if self.rejected_diagrams else pictured_effects(gray, self.layout, state)
        legible = {i: effect for i, effect in diagrams.items()
                   if state == self.seen and self.previous_diagrams.get(i) == effect}
        self.previous_diagrams = diagrams
        self.stable = self.stable + 1 if state == self.seen else 1
        self.seen = state
        if self.stable < 2:
            return idle
        columns, rows = len(xs) - 1, len(ys) - 1
        n = columns * rows
        target = (1 << n) - 1 if self.want_light else 0
        if (self.pending is not None and self.acknowledged and self.forecast
                and self.forecast["expected"] == target
                and (self.forecast["source"] == "measured" or self.forecast["calibrated"])):
            # A finish can repaint the entire board before its actual colors settle.
            self.finish_until = self.pending[2] + 2.5
        if state != target and obs.elapsed_s < self.finish_until:
            return idle
        if self.pending is not None:
            before, cell, when, _ = self.pending
            if before == state or not self.acknowledged:
                if obs.elapsed_s - when >= 2.5:
                    if before == state and self.acknowledged and self.pending_diagram is not None:
                        self.rejected_diagrams = True
                    self.pending = None
                    self.failures += 1
                return idle
            change = state ^ before
            if self.pending_diagram is not None:
                if self.pending_diagram == change:
                    self.diagram_examples.add(cell)
                else:
                    self.rejected_diagrams = True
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
        if state == target or self.failures >= 2:
            return idle
        calibrated = len(self.diagram_examples) >= 2 and not self.rejected_diagrams
        available = {**legible, **self.effects} if calibrated else self.effects
        plan = solving_clicks(available, state ^ target)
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
        self.pending_diagram = None if self.rejected_diagrams else legible.get(cell)
        effect = self.effects.get(cell, self.pending_diagram)
        self.forecast = (None if effect is None else
                         {"effect": effect, "expected": state ^ effect,
                          "source": "measured" if cell in self.effects else "diagram",
                          "calibrated": calibrated, "examples": len(self.diagram_examples)})
        self.acknowledged = False
        return "click", {"x": round(x * dims[0] / image.width), "y": round(y * dims[1] / image.height)}
