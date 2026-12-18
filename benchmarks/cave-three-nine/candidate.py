"""Frozen candidate reader for reproducing both the participant and practice optical results."""
import re
from pathlib import Path
import sys

from PIL import Image

STUDY = Path(__file__).resolve().parents[1]/"cavebots/touching-digits"
sys.path.append(str(STUDY))
from decoder import CAVE_DIGITS, CAVE_EIGHT_OFFSET, cave_touching_digits


def cave_lower_loop(glyph, digit):
    """A nine opens on the lower left; an eight encloses a second counter."""
    width, height = glyph.size
    band = glyph.crop((0, 5 * height // 8, width, 3 * height // 4 + 1))
    middle = width // 2
    left = bytes(band.crop((0, 0, (width + 1) // 2, band.height)).getprojection()[1])
    if b"\x00\x00" in left:
        return 9
    center = band.crop((middle - 1, 0, middle + 1, band.height)).getprojection()[1]
    right = band.crop((middle + 1, 0, width, band.height)).getprojection()[1]
    enclosed = bytes(a and not b and c for a, b, c in zip(left, center, right))
    if b"\x01\x01" in enclosed:
        return 8
    return digit


def read_number(hud, x, *, practice=False):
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
        glyph = glyph.crop(box)
        small = glyph.resize((8, 10), Image.Resampling.BOX)
        bits = int.from_bytes(small.convert('1', dither=Image.Dither.NONE).tobytes(), 'big')
        errors = [(bits ^ sample).bit_count() for sample in CAVE_DIGITS]
        offset_error = (bits ^ CAVE_EIGHT_OFFSET).bit_count()
        if practice and offset_error <= 2:
            errors[8] = min(errors[8], offset_error)
        digit = errors.index(min(errors))
        if errors[digit] > 23:
            return None
        if digit == 9 and errors[3] <= min(23, errors[9] + 8):
            # Three opens on the upper left. Nine keeps its upper loop closed.
            w, h = glyph.size
            upper_left = glyph.crop((0, h // 4, (w + 1) // 2, (h + 1) // 2))
            if b"\x00\x00" in bytes(upper_left.getprojection()[1]):
                digit = 3
        if digit in (8, 9) and max(errors[8], errors[9]) <= 23 and abs(errors[8] - errors[9]) <= 8:
            digit = cave_lower_loop(glyph, digit)
        digits.append(str(digit))
        previous = right
    return int(''.join(digits)) if digits else None
