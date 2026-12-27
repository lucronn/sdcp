"""Offline test of a single interior gap between the dark and colored parts of a square."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image, ImageChops

from hosts import HERE, read
from outline_audit import native_center


def outlined_player(colors, observed):
    """Only adjust a dense estimate when the complete boundary is visible."""
    if observed is None:
        return None
    x, y, _ = observed
    ink = colors.car
    # A 16-pixel square, a one-pixel exterior and one pixel of search on each side.
    if not (10 <= x <= ink.width - 10 and ink.height // 2 + 10 <= y <= ink.height - 10):
        return observed
    extent = ink.crop((x - 10, y - 10, x + 10, y + 10)).getbbox()
    if extent is None:
        return observed
    left, top, right, bottom = extent
    if right - left != 16 or bottom - top != 16 or not (1 <= left <= 3 and 1 <= top <= 3):
        return observed
    cx, cy = x + left - 2, y + top - 2
    box = (cx - 8, cy - 8, cx + 8, cy + 8)
    if colors.hazards.crop(box).getbbox():
        return observed
    fill = colors.filled.crop(box).tobytes()
    first = fill.find(b"\xff")
    if first < 32 or first > 224 or first % 16 or fill[first:] != b"\xff" * (256 - first):
        return observed
    # The last dark row is the only place where the interior can be missing.
    square = ink.crop(box).tobytes()
    boundary = square[first - 16:first]
    if square.count(0) != boundary[1:-1].count(0):
        return observed
    health = colors.filled.crop((cx - 5, cy - 6, cx + 6, cy + 7)).histogram()[255] / 143
    return cx, cy, health


def reject_incomplete(colors, observed, box):
    left, y, right, _ = box
    x, cy, _ = observed
    cases = {}
    for reason, plane, point, value in (
        ("missing left side", "car", (left - 1, y), 0),
        ("missing right side", "car", (right, y), 0),
        ("second gap", "car", (x, y - 1), 0),
        ("orange overlap", "hazards", (x, y), 255),
        ("split fill", "filled", (x, y + 1), 0),
        ("occupied outside", "car", (left - 2, cy), 255),
    ):
        mask = getattr(colors, plane).copy()
        mask.putpixel(point, value)
        cases[reason] = outlined_player(colors._replace(**{plane: mask}), observed) is observed
    for reason, dx, dy in (("side clipped", 2-x, 0), ("panel clipped", 0, 129-cy)):
        shifted = tuple(ImageChops.offset(mask, dx, dy) for mask in colors)
        prior = (x + dx, cy + dy, observed[2])
        cases[reason] = outlined_player(type(colors)(*shifted), prior) is prior
    cases["missing car"] = outlined_player(colors, None) is None
    assert all(cases.values())
    return cases


def readings(jpegs, source, kit, evidence):
    sys.path[:0] = [str(source), str(kit)]
    import agent

    assert sha256(Path(agent.__file__).read_bytes()).hexdigest() == read(HERE / "package.json")["agent"]
    report = read(evidence)
    masks = {}
    labels = {}
    for host, outcome in report["outcomes"].items():
        jpeg = (jpegs / f"{host}-{report['frame']}.jpg").read_bytes()
        assert sha256(jpeg).hexdigest() == outcome["image"]
        masks[host] = agent.race_colors(agent.track_image(jpeg))
        labels[host] = native_center(jpeg, outcome["observed"]["center"])
        assert labels[host] is not None
    assert labels["mac"][:2] == labels["ubuntu"][:2]
    expected = labels["mac"][:2]
    left, y, right, end = report["changed_car_mask_box"]
    assert end == y + 1 and right - left == 14
    box = (left, y, right, end)
    assert masks["ubuntu"].car.crop(box).getextrema() == (0, 0)
    assert masks["mac"].car.crop(box).getextrema() == (255, 255)
    outcomes = {}
    for host, colors in masks.items():
        baseline = agent.track_player(colors.car, colors.filled)
        assert list(baseline[:2]) == report["outcomes"][host]["observed"]["center"]
        inputs = Counter()
        corrected = Counter()
        mask = colors.car.copy()
        changed = colors._replace(car=mask)
        for pattern in range(1 << (right - left)):
            row = bytes(255 * ((pattern >> index) & 1) for index in range(right - left))
            mask.paste(Image.frombytes("L", (right - left, 1), row), box)
            before = agent.track_player(mask, colors.filled)
            after = outlined_player(changed, before)
            assert after[:2] == expected
            inputs[(*before[:2], round(before[2] * 143))] += 1
            corrected[(*after[:2], round(after[2] * 143))] += 1
        assert len(corrected) == 1
        outcomes[host] = dict(total=sum(inputs.values()), before=inputs.most_common(),
                              corrected=corrected.most_common(), native=labels[host])
    original = masks["ubuntu"]
    prior = agent.track_player(original.car, original.filled)
    return dict(frame=report["frame"], outcomes=outcomes, exclusions=reject_incomplete(original, prior, box))


if __name__ == "__main__":
    print(json.dumps(readings(*(Path(s).resolve() for s in sys.argv[1:])), indent=2))
