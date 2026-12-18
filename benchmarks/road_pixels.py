"""Read the road visible in a race screenshot using the benchmark's portable pixel readers."""
import argparse
import csv
from functools import lru_cache
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from typing import NamedTuple

from PIL import Image, ImageChops, ImageFilter

def threshold(limit):
    return [255 if v > limit else 0 for v in range(256)]


def channel_mask(channel, table):
    """Apply a precomputed byte table to a single-channel image."""
    pixels = channel.tobytes().translate(table)
    return Image.frombuffer('L', channel.size, pixels, 'raw', 'L', 0, 1)


WHITE_RUNS = re.compile(b'\xff\xff*')


TRACK_SIZE = 256


DARK_CAR = bytes(255 if v < 65 else 0 for v in range(256))


@lru_cache(maxsize=16)
def track_threshold(limit):
    return bytes(threshold(limit))


def track_mask(channel, limit):
    return channel_mask(channel, track_threshold(limit))


def track_image(jpeg, *, expected_size=None):
    with Image.open(BytesIO(jpeg)) as source:
        width, height = source.size
        if expected_size is not None and source.size != expected_size:
            return None
        square = source if source.mode == 'RGB' else source.convert('RGB')
        if width != height:
            side = min(width, height)
            left, top = (width - side) // 2, (height - side) // 2
            square = square.crop((left, top, left + side, top + side))
        sample = square.resize((320, 320), Image.Resampling.BILINEAR)
    red, _, blue = sample.split()
    # The tan playfield ends at the white page margins.
    board = track_mask(ImageChops.subtract(red, blue), 45).getbbox()
    if board is None or min(board[2] - board[0], board[3] - board[1]) < 100:
        return None
    return sample.crop(board).resize((TRACK_SIZE, TRACK_SIZE), Image.Resampling.BILINEAR)


def partly_visible_square(ink, density, near=None):
    """Locate a single compact square from surviving ink on its four sides."""
    width, height = ink.size
    vertical = ink.filter(ImageFilter.BoxBlur((0, 5))).tobytes()
    horizontal = ink.filter(ImageFilter.BoxBlur((5, 0))).tobytes()
    centers = track_mask(density, 105).tobytes()
    candidates = []
    for match in WHITE_RUNS.finditer(centers):
        for index in range(match.start(), match.end()):
            y, x = divmod(index, width)
            if not 10 <= x < width - 10 or not 10 <= y < height - 10:
                continue
            if near and max(abs(x - near[0]), abs(y - near[1])) > 5:
                continue
            # Compare the inside and outside of opposite edges. Background, a
            # narrow stripe, and the smaller square pickups cannot supply all four.
            edges = (vertical[index-6] - vertical[index-10], vertical[index+6] - vertical[index+10],
                     horizontal[index-6*width] - horizontal[index-10*width],
                     horizontal[index+6*width] - horizontal[index+10*width])
            score = sum(edges)
            if min(edges) >= 18 and score >= 490:
                candidates.append((score, x, y))
    if not candidates:
        return None
    peak, x, y = max(candidates)
    if any(score >= .85 * peak and max(abs(px-x), abs(py-y)) > 7 for score, px, py in candidates):
        return None
    # Adjacent equally plausible centers are the plateau of one square.
    support = [(px, py) for score, px, py in candidates if score >= peak - 35]
    return (round(sum(px for px, _ in support)/len(support)),
            round(sum(py for _, py in support)/len(support)))


def track_player(ink, filled, near=None):
    # Damage replaces the top portion of the racer with black. A dense square
    # of either color distinguishes the racer from the smaller pickups.
    top = TRACK_SIZE // 2
    lower = ink.crop((0, top, TRACK_SIZE, TRACK_SIZE))
    density = lower.filter(ImageFilter.BoxBlur(6))
    box = track_mask(density, 195).getbbox()
    if box and box[2] - box[0] <= 25 and box[3] - box[1] <= 25:
        x = (box[0] + box[2]) // 2
        y = top + (box[1] + box[3]) // 2
    else:
        found = partly_visible_square(lower, density, (near[0], near[1] - top) if near else None)
        if found is None:
            return None
        x, cy = found
        y = top + cy
    health = filled.crop((x - 5, y - 6, x + 6, y + 7)).histogram()[255] / 143
    return x, y, health


class RaceColors(NamedTuple):
    menu_blue: Image.Image
    car: Image.Image
    filled: Image.Image
    hazards: Image.Image
    line: Image.Image
    pickups: Image.Image
    mixed: Image.Image


def race_colors(image):
    red, green, blue = image.split()
    bright_blue = track_mask(ImageChops.subtract(blue, red), 80)
    red_over_green = ImageChops.subtract(red, green)
    green_over_blue = ImageChops.subtract(green, blue)
    green_over_red = ImageChops.subtract(green, red)
    purple = ImageChops.darker(track_mask(ImageChops.subtract(blue, green), 52),
                               track_mask(red_over_green, 2))
    filled = ImageChops.lighter(bright_blue, purple)
    dark = channel_mask(ImageChops.lighter(ImageChops.lighter(red, green), blue), DARK_CAR)
    hazards = ImageChops.darker(track_mask(red_over_green, 55), track_mask(green_over_blue, 85))
    line = ImageChops.darker(track_mask(green_over_red, 10), track_mask(green_over_blue, 50))
    pickups = ImageChops.darker(bright_blue, track_mask(green_over_red, 40))
    mixed = ImageChops.darker(track_mask(red_over_green, 42), track_mask(green_over_blue, 65))
    return RaceColors(bright_blue, ImageChops.lighter(dark, filled), filled, hazards,
                      ImageChops.lighter(line, purple), pickups, mixed)


def identical_row_bands(pixels, width, height):
    """Yield half-open vertical bands of byte-identical rows in a packed mask."""
    top = 0
    row = pixels[:width]
    for y in range(1, height):
        following = pixels[y * width:(y + 1) * width]
        if following != row:
            yield top, y
            top, row = y, following
    if height:
        yield top, height


def component_boxes(mask, join_letters=False):
    # Join letters across narrow gaps, retaining the original mask for reading.
    joined = mask
    for distance in (1, 2, 4) if join_letters else ():
        joined = ImageChops.lighter(joined, ImageChops.offset(joined, distance, 0))
    width, height = joined.size
    pixels = joined.tobytes()
    traced = portable_component_boxes(pixels, width, height)
    extension = 7 if join_letters else 0
    return [
        (l, t, r - extension, b)
        for l, t, r, b in traced
        if (
            (5 <= b - t <= 55 and 7 <= r - l - extension <= 220)
            if join_letters
            else (b - t >= 2 and r - l >= 2)
        )
    ]


def portable_component_boxes(pixels, width, height):
    parents = []
    boxes = []

    def root(i):
        while parents[i] != i:
            parents[i] = parents[parents[i]]
            i = parents[i]
        return i

    previous = []
    for y, band_bottom in identical_row_bands(pixels, width, height):
        row = []
        j = 0
        for run in WHITE_RUNS.finditer(pixels, y * width, (y + 1) * width):
            x1, x2 = run.start() - y * width, run.end() - y * width
            while j < len(previous) and previous[j][1] < x1:
                j += 1
            k = j
            group = None
            while k < len(previous) and previous[k][0] <= x2:
                ancestor = root(previous[k][2])
                if group is None:
                    group = ancestor
                elif ancestor != group:
                    parents[ancestor] = group
                    other = boxes[ancestor]
                    box = boxes[group]
                    box[0] = min(box[0], other[0])
                    box[1] = min(box[1], other[1])
                    box[2] = max(box[2], other[2])
                k += 1
            if group is None:
                group = len(boxes)
                parents.append(group)
                boxes.append([x1, y, x2, band_bottom])
            else:
                box = boxes[group]
                box[0] = min(box[0], x1)
                box[2] = max(box[2], x2)
                box[3] = band_bottom
            row.append((x1, x2, group))
        previous = row
    return [box for i, box in enumerate(boxes) if parents[i] == i]


def compact_boxes(mask):
    # Strongly saturated lettering and the field border can share these colors.
    return sorted([left, top, right, bottom]
                  for left, top, right, bottom in component_boxes(mask)
                  if 3 <= right - left <= 36 and 3 <= bottom - top <= 36)


def measure(jpeg):
    board = track_image(jpeg)
    if board is None:
        return {"board": None}
    colors = race_colors(board)
    menu_ink = colors.menu_blue.crop((30, 8, 226, 50)).histogram()[255] > 500
    if menu_ink:
        return {"upper_blue_letters": True}
    player = track_player(colors.car, colors.filled)
    line = colors.line.copy()
    pickups = colors.pickups.copy()
    # The upper-left score is printed in the pickup color. That overlaid
    # rectangle cannot supply an unambiguous pickup measurement.
    pickups.paste(0, (0, 0, 80, 26))
    car = None
    if player is not None:
        x, y, fill = player
        car = [x, y, round(100 * fill)]
        box = (x - 8, y - 8, x + 9, y + 9)
        line.paste(0, box)
        pickups.paste(0, box)

    # Return each stripe-colored run on the named row. Preserve gaps and
    # multiple candidates without choosing a route or extrapolating a center.
    stripe = []
    for y in range(12, 256, 24):
        row = line.crop((0, y, 256, y + 1)).tobytes()
        spans = [[match.start(), match.end() - 1]
                 for match in re.finditer(b"\xff{2,}", row)]
        if spans:
            stripe.append([y, spans])
    return {"car": car, "stripe": stripe, "orange": compact_boxes(colors.hazards),
            "blue": compact_boxes(pickups)}


def verify():
    folder = Path(__file__).resolve().parent
    count = 0
    with (folder/'matched-turns.csv').open(newline='') as stream:
        for row in csv.DictReader(stream):
            if row['lane'] == 'measurements':
                image = (folder/'frames'/f"{row['frame']}.jpg").read_bytes()
                reading = json.dumps(measure(image), separators=(',', ':')).encode()
                if (hashlib.sha256(image).hexdigest() != row['photo'] or
                        hashlib.sha256(reading).hexdigest() != row['content_sha256']):
                    raise ValueError(f"Frame {row['frame']} disagrees with the recorded model turn")
                count += 1
    if count != 12:
        raise ValueError(f'Expected 12 shared pictures, found {count}')
    print(f'All {count} screenshots reproduce the measurements sent to the model.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument('picture', type=Path, nargs='?')
    choice.add_argument('--verify', action='store_true')
    args = parser.parse_args()
    if args.verify:
        verify()
    else:
        print(json.dumps(measure(args.picture.read_bytes()), separators=(',', ':')))
