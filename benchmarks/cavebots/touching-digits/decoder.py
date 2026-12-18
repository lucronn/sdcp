from pathlib import Path
import re
import sys

from PIL import Image

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'reconciliation'))
from pixels import CAVE_DIGITS, CAVE_EIGHT_OFFSET


def cave_touching_digits(glyph):
    """Resolve two full-height digits joined by a thin stroke in the resource HUD."""
    width, height = glyph.size
    if not 18 <= width <= 30 or not 14 <= height <= 19:
        return None
    pixels = glyph.load()
    reading = None
    for cut in range(max(6, width - 15), min(15, width - 6) + 1):
        if sum(bool(pixels[cut - 1, y] and pixels[cut, y]) for y in range(height)) > 2:
            continue
        digits = []
        total_error = 0
        for left, right in ((0, cut), (cut, width)):
            half = glyph.crop((left, 0, right, height))
            box = half.getbbox()
            if box is None or box[1] > 1 or height - box[3] > 2:
                break
            sample = half.crop(box).resize((8, 10), Image.Resampling.BOX)
            bits = int.from_bytes(sample.convert('1', dither=Image.Dither.NONE).tobytes(), 'big')
            ranked = sorted(((bits ^ ref).bit_count(), d) for d, ref in enumerate(CAVE_DIGITS))
            error, digit = ranked[0]
            if error > 12 or ranked[1][0] - error < 5:
                break
            digits.append(str(digit))
            total_error += error
        if len(digits) == 2 and total_error <= 17:
            pair = ''.join(digits)
            if reading is not None and reading != pair:
                return None
            reading = pair
    return reading


def cave_number(hud, x, *, corrected=True):
    strip = hud.crop((x, 0, x + 80, hud.height))
    columns = bytes(strip.getprojection()[0])
    digits = []
    previous = None
    for run in re.finditer(b'\\x01+', columns):
        left, right = run.span()
        if previous is not None and left - previous >= 10:
            break
        glyph = strip.crop((left, 0, right, strip.height))
        box = glyph.getbbox()
        # A tooltip crossing the counter can supply a few pixels of another
        # line. Resizing these to a full digit would make spurious balances.
        if not (5 <= box[1] <= 7 and 20 <= box[3] <= 24):
            return None
        if right - left > 15:
            pair = cave_touching_digits(glyph.crop(box))
            if pair is None:
                return None
            digits.append(pair)
            previous = right
            continue
        glyph = glyph.crop(box).resize((8, 10), Image.Resampling.BOX)
        bits = int.from_bytes(glyph.convert('1', dither=Image.Dither.NONE).tobytes(), 'big')
        errors = [(bits ^ sample).bit_count() for sample in CAVE_DIGITS]
        offset_error = (bits ^ CAVE_EIGHT_OFFSET).bit_count()
        if corrected and offset_error <= 2:
            errors[8] = min(errors[8],offset_error)
        if min(errors) > 23:
            return None
        digits.append(str(errors.index(min(errors))))
        previous = right
    return int(''.join(digits)) if digits else None
