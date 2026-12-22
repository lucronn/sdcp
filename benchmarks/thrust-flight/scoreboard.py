"""Read the cyan score numerals, using labeled examples from the original baseline pictures."""

import json
from functools import lru_cache
from io import BytesIO
from pathlib import Path

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
# Separate, manually read frames from the first baseline flight. Frame numbering is the SDK's.
LABELS = {
    4: 0,
    16: 1,
    24: 2,
    32: 3,
    40: 4,
    48: 5,
    56: 6,
    64: 7,
    72: 8,
    80: 9,
    88: 10,
    96: 11,
    104: 12,
    112: 13,
    120: 14,
    128: 15,
    136: 16,
    144: 17,
    152: 18,
    160: 19,
    168: 20,
    176: 21,
    184: 22,
    192: 23,
    208: 23,
}


def glyphs(jpeg):
    with Image.open(BytesIO(jpeg)) as image:
        a = np.asarray(image.crop((300, 32, 404, 53))).astype(np.int16)
    r, g, b = a.transpose(2, 0, 1)
    mask = (b - r > 65) & (g > 91) & (b > 139)
    xs = np.flatnonzero(mask.any(axis=0))
    if not len(xs):
        return []
    shapes = []
    for band in np.split(xs, np.flatnonzero(np.diff(xs) > 1) + 1):
        ink = mask[:, band]
        ys = np.flatnonzero(ink.any(axis=1))
        if len(ys) < 6 or len(band) < 2:
            continue
        crop = ink[ys[0] : ys[-1] + 1]
        if len(band) > 13 or len(crop) > 19:
            return []
        scaled = Image.fromarray(crop.astype("uint8") * 255).resize(
            (9, 14), Image.Resampling.BILINEAR
        )
        shapes.append(np.packbits(np.asarray(scaled) > 110).tobytes().hex())
    return shapes


def examples(root):
    # The second September flight also shows a two-digit Best field, which moves
    # the Score glyphs to different subpixel positions. These labels were read
    # from the displayed numerals before checking the November flight scores.
    second = {
        496: 0,
        500: 1,
        508: 2,
        516: 3,
        524: 4,
        532: 5,
        540: 6,
        548: 7,
        556: 8,
        564: 9,
        572: 10,
        580: 11,
        588: 12,
        596: 13,
        604: 14,
        612: 15,
        620: 16,
        628: 17,
        636: 18,
        644: 19,
        652: 20,
        660: 21,
        668: 22,
        676: 23,
        684: 24,
        692: 25,
        700: 26,
        708: 27,
        716: 28,
        724: 29,
        732: 30,
        740: 31,
        748: 32,
        756: 33,
        764: 34,
    }
    data = {str(i): set() for i in range(10)}
    for name, labels in (("A-previous", LABELS), ("A-trial", second)):
        folder = root / name
        rows = {
            r["frame"]: r for r in json.loads((folder / "pictures.json").read_bytes())
        }
        for frame, label in labels.items():
            jpg = (folder / "pictures" / (rows[frame]["image"] + ".jpg")).read_bytes()
            for d, shape in zip(str(label), glyphs(jpg), strict=True):
                data[d].add(shape)
    return {d: sorted(shapes) for d, shapes in data.items()}


@lru_cache(maxsize=128)
def digit(shape):
    return match_digit(shape, templates())


def match_digit(shape, bank):
    n = int(shape, 16)
    errors = sorted(
        (min((n ^ v).bit_count() for v in shapes), key) for key, shapes in bank.items()
    )
    return (
        errors[0][1]
        if errors[0][0] <= 18 and errors[1][0] >= errors[0][0] + 3
        else None
    )


@lru_cache(maxsize=1)
def templates():
    return {
        k: [int(v, 16) for v in shapes]
        for k, shapes in json.loads((HERE / "digits.json").read_bytes()).items()
    }


def read_score(jpeg, lookup=digit):
    chars = [lookup(shape) for shape in glyphs(jpeg)]
    if not chars or None in chars or (len(chars) > 1 and chars[0] == "0"):
        return None
    return int("".join(chars))
