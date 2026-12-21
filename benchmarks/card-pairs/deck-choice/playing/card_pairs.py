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


def same_settled_face(a, b):
    if face_difference(a, b) < 17:
        return True
    # A settled card can put a printed edge halfway between two samples.
    # Interpolate within the same one-sample range as the initial comparison.
    offsets = ((-1,), (-1, 0), (0,), (0, 1), (1,))
    for fixed, moving in ((a, b), (b, a)):
        center = fixed[2:-2, 2:-2]
        for ys in offsets:
            for xs in offsets:
                count = len(ys) * len(xs)
                if count == 1:
                    continue
                neighbors = (
                    moving[2 + y : 22 + y, 2 + x : 22 + x] for y in ys for x in xs
                )
                if difference(center, sum(neighbors) // count) < 17:
                    return True
    return False


def frame_families(image, rects):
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
    return families.items()


def framed_rows(image, rects):
    for (w, h), members in frame_families(image, rects):
        if not 4 <= len(members) <= 150:
            continue
        tolerance_y = max(2, h * 0.07)
        ys = buckets([(t + b) / 2 for l, t, r, b in members], tolerance_y)
        if len(ys) < 2:
            continue
        rows = [
            buckets(
                [
                    (l + r) / 2
                    for l, t, r, b in members
                    if abs((t + b) / 2 - y) <= tolerance_y
                ],
                max(2, w * 0.07),
            )
            for y in ys
        ]
        lengths = [len(row) for row in rows]
        if min(lengths) < 2 or max(lengths) - min(lengths) > 1 or sum(lengths) > 72:
            continue
        if np.ptp([(row[0] + row[-1]) / 2 for row in rows]) > max(3, w * 0.12):
            continue
        # On a rectangular board the same column is observed across all rows.
        # Pool those readings to retain its original subpixel center estimate.
        if min(lengths) == max(lengths):
            common = buckets([(l + r) / 2 for l, t, r, b in members], max(2, w * 0.07))
            if len(common) == lengths[0]:
                rows = [common for _ in ys]
        gaps_x = np.concatenate([np.diff(row) for row in rows])
        if any(
            min(gaps) < dim * 0.85 or np.ptp(gaps) > max(4, 0.12 * max(gaps))
            for gaps, dim in ((gaps_x, w), (np.diff(ys), h))
        ):
            continue
        boxes = [
            (x - w // 2, y - h // 2, x + (w + 1) // 2, y + (h + 1) // 2)
            for y, row in zip(ys, rows)
            for x in row
        ]
        yield len(boxes) * w * h, boxes, [sample(image, b) for b in boxes]


def board_layout(grids):
    for _, boxes, samples in grids:
        if len(boxes) % 2 == 0 and all(
            difference(face, samples[0]) <= 20 for face in samples
        ):
            return boxes, samples
    return None


def deck_option(grids, info):
    brief = (info.get("description", "") + " " + info.get("controls", "")).lower()
    if not re.search(r"\b(?:choose|select|pick)\s+any\s+deck\b", brief):
        return None
    for _, boxes, samples in grids:
        if not all(np.ptp(face, axis=(0, 1)).max() > 40 for face in samples):
            continue
        if all(
            difference(a, b) > 25 for i, a in enumerate(samples) for b in samples[:i]
        ):
            return boxes, samples
    return None


def repeated_backs(image, rects):
    for (w, h), members in frame_families(image, rects):
        if min(w, h) < min(image.size) * 0.07 or not 4 <= len(members) <= 72:
            continue
        centers = {}
        for box in members:
            l, t, r, b = box
            centers[(round((l + r) / 8), round((t + b) / 8))] = box
        faces = [sample(image, box) for box in centers.values()]
        if any(sum(difference(a, b) <= 15 for b in faces) >= 4 for a in faces):
            return True
    return False


def margin_points(image):
    # Look for a quiet patch in the margin, away from the cards and their artwork.
    w, h = image.size
    candidates = [
        (round(w * x), round(h * y))
        for x, y in ((0.96, 0.96), (0.04, 0.96), (0.96, 0.04), (0.04, 0.04))
    ]

    def texture(point):
        x, y = point
        patch = np.asarray(image.crop((x - 4, y - 4, x + 5, y + 5)), dtype=np.float32)
        return patch.std(axis=(0, 1)).max()

    # Treat small JPEG variation in a flat margin as equivalent. Another
    # corner can be tried if the pointer still covers the expected board.
    return sorted(candidates, key=lambda point: max(0, texture(point) - 6))


class CardPairs:
    def __init__(self):
        self.layout = None
        self.backs = []
        self.memory = {}
        self.finished = set()
        self.rejected = set()
        self.saw_both = False
        self.longest_rejection = None
        self.retained = None
        self.previous = []
        self.turn = []
        self.pending = None
        self.acted = -10.0
        self.next_search = 0.0
        self.shape = None
        self.start_allowed = True
        self.start_time = -10.0
        self.seen_option = None
        self.deck_requested = False
        self.awaiting_deck_receipt = False
        self.parking = None
        self.remaining_margins = None
        self.settle_until = 0
        self.last_observation = None

    def available(self, i, hidden):
        return [
            j for j in hidden if j != i and (min(i, j), max(i, j)) not in self.rejected
        ]

    def partner(self, i, choices, *, explore=False):
        if i not in self.memory:
            return None
        distance, closest = min(
            (
                (face_difference(self.memory[i], self.memory[j]), j)
                for j in choices
                if j in self.memory
            ),
            default=(float("inf"), None),
        )
        if distance < 17:
            return closest
        if explore:
            return next((j for j in choices if j not in self.memory), closest)
        return None

    def choose_first(self, hidden):
        for i in hidden:
            if self.partner(i, self.available(i, hidden)) is not None:
                return i
        remaining = [i for i in hidden if self.available(i, hidden)]
        return next(
            (i for i in remaining if i not in self.memory),
            remaining[0] if remaining else None,
        )

    def act(self, image, obs, components, label_shapes, label_shape, label_error):
        wait = "skip", {}
        now = obs.elapsed_s
        if self.shape is not None and self.shape != image.size:
            self.__init__()
        self.shape = image.size
        if now < self.settle_until:
            return wait
        if self.layout is None:
            if self.awaiting_deck_receipt:
                reply = obs.last_action or {}
                if reply.get("tool") == "click" and (
                    reply.get("ok") is False
                    or any(reply.get(key) for key in ("dropped", "replaced", "error"))
                ):
                    self.deck_requested = False
                self.awaiting_deck_receipt = False
            if now < self.next_search:
                return wait
            self.next_search = now + 0.6
            rects = rectangles(image, components)
            grids = sorted(
                framed_rows(image, rects), key=lambda item: item[0], reverse=True
            )
            layout = board_layout(grids)
            if layout is None:
                if (
                    self.deck_requested
                    and now - self.start_time >= 1.6
                    and self.remaining_margins != []
                    and repeated_backs(image, rects)
                ):
                    if self.remaining_margins is None:
                        self.remaining_margins = margin_points(image)
                    self.parking = self.remaining_margins.pop(0)
                    return self.park(image, obs)
                if (
                    self.deck_requested
                    or not self.start_allowed
                    or now - self.start_time < 1.6
                ):
                    return wait
                option = deck_option(grids, obs.info)
                if option is not None:
                    boxes, samples = option
                    stable = (
                        self.seen_option is not None
                        and self.seen_option[0] == boxes
                        and all(
                            difference(a, b) < 7
                            for a, b in zip(self.seen_option[1], samples)
                        )
                    )
                    self.seen_option = option
                    if not stable:
                        return wait
                    l, t, r, b = boxes[0]
                    self.deck_requested = self.awaiting_deck_receipt = True
                    self.start_time = now
                    return self.click(((l + r) / 2, (t + b) / 2), image, obs)
                self.seen_option = None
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
        if self.pending is not None:
            receipt = obs.last_action or {}
            self.pending = None
            if (
                receipt.get("tool") != "click"
                or receipt.get("ok") is not True
                or receipt.get("dropped")
                or receipt.get("replaced")
                or receipt.get("error")
            ):
                self.turn.pop()
                self.saw_both = False
            elif self.parking is not None:
                return self.park(image, obs)
        current = [sample(image, b) for b in self.layout]
        covered = {
            i for i, face in enumerate(current) if difference(face, self.backs[i]) < 13
        }
        if self.finished and len(covered) == len(current):
            self.__init__()
            return wait
        if self.retained and set(self.retained) <= covered:
            self.rejected.add(self.retained)
            self.retained = None
        retained = set(self.retained or ())
        hidden = sorted(covered - self.finished - retained)
        excluded = set(self.turn) | self.finished | retained
        # A modal, resize or new board can change many untouched cells at once.
        if sum(i not in excluded and i not in hidden for i in range(len(current))) > 1:
            # Matched cards may fly across other squares on their way off the
            # board. Hold still until the unaffected backs can be verified again.
            if len(self.turn) == 2 and now - self.acted <= 4.5:
                a, b = self.turn
                if (
                    a in self.memory
                    and b in self.memory
                    and same_settled_face(self.memory[a], self.memory[b])
                ):
                    self.previous = current
                    return wait
            self.layout = None
            self.memory.clear()
            self.finished.clear()
            self.rejected.clear()
            self.saw_both = False
            self.retained = self.longest_rejection = None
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
            self.saw_both = False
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
        # The board accepted another card while the previous two stayed up.
        if self.retained and stable and retained.isdisjoint(covered):
            self.finished.update(self.retained)
            self.retained = None
        if len(self.turn) == 2:
            a, b = self.turn
            if a in stable and b in stable:
                self.saw_both = True
            if a in hidden and b in hidden:
                if now - self.acted < 0.6:
                    return wait
                if self.saw_both:
                    self.rejected.add((min(a, b), max(a, b)))
                    self.longest_rejection = max(
                        self.longest_rejection or 0, now - self.acted
                    )
                self.turn.clear()
            elif (
                now - self.acted >= 1.55
                and {a, b} <= stable
                and same_settled_face(current[a], current[b])
            ):
                self.finished.update((a, b))
                self.turn.clear()
            elif (
                now - self.acted >= 1.55
                and a in self.memory
                and b in self.memory
                and same_settled_face(self.memory[a], self.memory[b])
                and a not in hidden
                and b not in hidden
                and all(np.ptp(current[i], axis=(0, 1)).max() < 20 for i in (a, b))
            ):
                self.finished.update((a, b))
                self.turn.clear()
            elif now - self.acted >= 2.2 and b in hidden and a in stable:
                self.turn.pop()
            elif (
                self.retained is None
                and self.longest_rejection is not None
                and now - self.acted >= max(2.2, 2 * self.longest_rejection)
                and {a, b} <= stable
                and hidden
            ):
                # Try a covered square after both faces have stayed visible for
                # twice the longest witnessed mismatch. Keep the pair provisional
                # until the next revealed face establishes that play advanced.
                self.retained = (min(a, b), max(a, b))
                self.turn.clear()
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
            target = self.partner(i, self.available(i, hidden), explore=True)
        else:
            target = self.choose_first(hidden)
        if target is None:
            return wait
        self.saw_both = False
        self.turn.append(target)
        self.pending = target
        self.acted = now
        l, t, r, b = self.layout[target]
        return self.click(((l + r) / 2, (t + b) / 2), image, obs)

    def park(self, image, obs):
        self.settle_until = obs.elapsed_s + 0.35
        _, params = self.click(self.parking, image, obs)
        return "move", params

    @staticmethod
    def click(point, image, obs):
        x, y = point
        return "click", {
            "x": round(x * obs.info["width"] / image.width),
            "y": round(y * obs.info["height"] / image.height),
        }
