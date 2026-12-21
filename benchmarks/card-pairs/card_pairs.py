"""Play a documented card-pair board from the backs and faces seen on screen."""

import re

from PIL import Image, ImageChops, ImageFilter

try:
    import numpy as np
except ModuleNotFoundError as exc:
    if exc.name != "numpy":
        raise
    np = None


def pair_controls(controls, goal):
    brief = (controls + " " + goal).lower()
    return bool(
        np is not None
        and re.search(r"\b(?:cards?|tiles?)\b", brief)
        and re.search(r"\bpairs?\b", brief)
        and re.search(r"\bmatch(?:ing|es)?\b|\bidentical\b", brief)
        and re.search(r"\b(?:flip|reveal|turn|face[- ]?down|covered|hidden)\b", brief)
        and re.search(r"\b(?:tap|click|select)\b", controls.lower())
    )


def edges(image):
    # A card frame can be visible in just one colour channel.
    channels = [
        ImageChops.subtract(
            x.filter(ImageFilter.MaxFilter(3)), x.filter(ImageFilter.MinFilter(3))
        )
        for x in image.split()
    ]
    return ImageChops.lighter(ImageChops.lighter(channels[0], channels[1]), channels[2])


def rectangles(image, boxes):
    edge = edges(image)
    candidates = set()
    for level in (24, 60):
        candidates.update(boxes(edge.point(lambda v: 255 if v >= level else 0)))
    return sorted(candidates)


def start_button(image, rects, words, shape, error):
    choices = []
    for l, t, r, b in rects:
        w, h = r - l, b - t
        if not (w >= 60 and 12 <= h <= image.height / 5 and 1.8 < w / h < 20):
            continue
        pad = max(3, round(h * 0.17))
        inside = image.crop((l + pad, t + pad, r - pad, b - pad)).convert("L")
        low, high = inside.getextrema()
        if high - low < 40:
            continue
        light = inside.point(lambda v: 255 if v > (low + high) / 2 else 0)
        if light.histogram()[255] > inside.width * inside.height / 2:
            light = ImageChops.invert(light)
        ink = light.getbbox()
        if ink is None:
            continue
        text = light.crop(ink)
        if text.width < 12 or text.height < 4:
            continue
        read = [(shape(text), text.width / text.height)]
        distance = min(error(read, template) for template in words)
        if distance < 0.56:
            choices.append((distance, ((l + r) // 2, (t + b) // 2)))
    if not choices:
        return None
    choices.sort()
    if any(
        pos != choices[0][1]
        and abs(pos[1] - choices[0][1][1]) > 4
        and score < choices[0][0] + 0.08
        for score, pos in choices[1:]
    ):
        return None
    return choices[0][1]


def buckets(values, tolerance):
    groups = []
    for value in sorted(values):
        if groups and abs(value - np.mean(groups[-1])) <= tolerance:
            groups[-1].append(value)
        else:
            groups.append([value])
    return [round(np.mean(g)) for g in groups]


def sample(image, box):
    # Retain a small colour signature; exclude round corners and the hover border.
    l, t, r, b = box
    dx, dy = round((r - l) * 0.14), round((b - t) * 0.14)
    return np.asarray(
        image.crop((l + dx, t + dy, r - dx, b - dy)).resize(
            (24, 24), Image.Resampling.BOX
        ),
        dtype=np.int16,
    )


def difference(a, b):
    delta = np.abs(a - b).mean(axis=2)
    # Sparse symbols on a plain card still carry identity.
    return float(np.partition(delta.ravel(), -96)[-96:].mean())


def face_difference(a, b):
    # Rounding a grid center can shift the same small emblem by one sample.
    errors = (
        difference(a[2:-2, 2:-2], b[2 + dy : 22 + dy, 2 + dx : 22 + dx])
        for dy in (0, -1, 1)
        for dx in (0, -1, 1)
    )
    return min(errors)


def board_layout(image, rects):
    small = [
        (l, t, r, b)
        for l, t, r, b in rects
        if 14 <= r - l <= image.width * 0.44
        and 14 <= b - t <= image.height * 0.46
        and 0.35 < (r - l) / (b - t) < 3
    ]
    families = {}
    for box in small:
        l, t, r, b = box
        family = next(
            (
                k
                for k in families
                if abs((r - l) - k[0]) <= max(2, k[0] * 0.045)
                and abs((b - t) - k[1]) <= max(2, k[1] * 0.045)
            ),
            (r - l, b - t),
        )
        families.setdefault(family, []).append(box)
    grids = []
    for (w, h), members in families.items():
        if not 4 <= len(members) <= 150:
            continue
        xs = buckets([(l + r) / 2 for l, t, r, b in members], max(2, w * 0.07))
        ys = buckets([(t + b) / 2 for l, t, r, b in members], max(2, h * 0.07))
        count = len(xs) * len(ys)
        if min(len(xs), len(ys)) < 2 or count % 2 or count > 72:
            continue
        if any(
            min(np.diff(axis)) < dim * 0.85
            or np.ptp(np.diff(axis)) > max(4, 0.12 * max(np.diff(axis)))
            for axis, dim in ((xs, w), (ys, h))
        ):
            continue
        if any(
            not any(
                abs(x - (l + r) / 2) <= max(2, w * 0.07)
                and abs(y - (t + b) / 2) <= max(2, h * 0.07)
                for l, t, r, b in members
            )
            for y in ys
            for x in xs
        ):
            continue
        boxes = [
            (x - w // 2, y - h // 2, x + (w + 1) // 2, y + (h + 1) // 2)
            for y in ys
            for x in xs
        ]
        samples = [sample(image, b) for b in boxes]
        if max(difference(v, samples[0]) for v in samples) > 20:
            continue
        grids.append((count * w * h, boxes, samples))
    if not grids:
        return None
    return max(grids, key=lambda v: v[0])[1:]


class CardPairs:
    def __init__(self):
        self.layout = None
        self.backs = []
        self.memory = {}
        self.finished = set()
        self.previous = []
        self.turn = []
        self.pending = None
        self.acted = -10.0
        self.next_search = 0.0
        self.shape = None
        self.start_allowed = True
        self.start_time = -10.0
        self.last_observation = None

    def partner(self, i, hidden):
        if i not in self.memory:
            return None
        matches = [
            j
            for j in hidden
            if j != i
            and j in self.memory
            and face_difference(self.memory[i], self.memory[j]) < 17
        ]
        return matches[0] if len(matches) == 1 else None

    def choose_first(self, hidden):
        for i in hidden:
            if self.partner(i, hidden) is not None:
                return i
        return next((i for i in hidden if i not in self.memory), None)

    def act(self, image, obs, components, label_shapes, label_shape, label_error):
        wait = "skip", {}
        now = obs.elapsed_s
        if self.shape is not None and self.shape != image.size:
            self.__init__()
        self.shape = image.size
        if self.layout is None:
            if now < self.next_search:
                return wait
            self.next_search = now + 0.6
            rects = rectangles(image, components)
            layout = board_layout(image, rects)
            if layout is None:
                if not self.start_allowed or now - self.start_time < 1.6:
                    return wait
                words = [
                    label_shapes(w)[1]
                    for w in ("Start New Game", "Start Game", "Play", "Start")
                ]
                point = start_button(image, rects, words, label_shape, label_error)
                if point is None:
                    return wait
                self.start_time = now
                return self.click(point, image, obs)
            self.layout, self.backs = layout
            self.previous = list(self.backs)
            self.start_allowed = False
        current = [sample(image, b) for b in self.layout]
        hidden = [
            i
            for i, face in enumerate(current)
            if i not in self.finished and difference(face, self.backs[i]) < 13
        ]
        if self.pending is not None:
            receipt = obs.last_action or {}
            if (
                receipt.get("tool") != "click"
                or receipt.get("ok") is not True
                or receipt.get("dropped")
                or receipt.get("error")
            ):
                self.turn.pop()
            self.pending = None
        excluded = set(self.turn) | self.finished
        # A modal, resize or new board can change many untouched cells at once.
        if sum(i not in excluded and i not in hidden for i in range(len(current))) > 1:
            self.layout = None
            self.memory.clear()
            self.finished.clear()
            self.turn.clear()
            self.previous = []
            self.start_allowed = False
            return wait
        gap = (
            self.last_observation is not None
            and not 0.15 <= now - self.last_observation <= 0.25
        )
        self.last_observation = now
        if gap:
            self.previous = current
            return wait
        stable = set()
        for i in self.turn:
            face = current[i]
            if (
                i not in hidden
                and difference(face, self.backs[i]) > 23
                and difference(face, self.previous[i]) < 7
                and np.ptp(face, axis=(0, 1)).max() > 24
            ):
                stable.add(i)
                self.memory[i] = face
        self.previous = current
        if len(self.turn) == 2:
            a, b = self.turn
            if a in hidden and b in hidden:
                if now - self.acted < 0.6:
                    return wait
                self.turn.clear()
            elif (
                now - self.acted >= 1.55
                and {a, b} <= stable
                and face_difference(current[a], current[b]) < 17
            ):
                self.finished.update((a, b))
                self.turn.clear()
            elif (
                now - self.acted >= 1.55
                and a in self.memory
                and b in self.memory
                and face_difference(self.memory[a], self.memory[b]) < 17
                and a not in hidden
                and b not in hidden
                and all(np.ptp(current[i], axis=(0, 1)).max() < 20 for i in (a, b))
            ):
                self.finished.update((a, b))
                self.turn.clear()
            elif now - self.acted >= 2.2 and b in hidden and a in stable:
                self.turn.pop()
            else:
                return wait
        if len(self.turn) == 1:
            i = self.turn[0]
            if i in hidden and now - self.acted > 1.6:
                self.turn.clear()
            elif i not in stable:
                return wait
        if self.turn:
            i = self.turn[0]
            target = self.partner(i, hidden)
            if target is None:
                target = next((j for j in hidden if j not in self.memory), None)
        else:
            target = self.choose_first(hidden)
        if target is None:
            return wait
        self.turn.append(target)
        self.pending = target
        self.acted = now
        l, t, r, b = self.layout[target]
        return self.click(((l + r) / 2, (t + b) / 2), image, obs)

    @staticmethod
    def click(point, image, obs):
        x, y = point
        return "click", {
            "x": round(x * obs.info["width"] / image.width),
            "y": round(y * obs.info["height"] / image.height),
        }
