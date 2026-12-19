"""Optical functions from the installed contestant, in source order."""
import re

from PIL import Image


CAVE_DIGITS = (
    0x7effc7cfdffbe3e7fffe, 0xf8f8f878787818787eff, 0xfeffc3070e1c38fcfefe,
    0xfeffc3031f1f07c3ffff, 0x6c6c6c6c6ffff7e0606, 0xfffec0c0febf037ffefc,
    0x7cf8c0c0feffc3c3fffe, 0xff5f0307061c3870e0c0, 0x7effc3c3ffffc3c3effe,
    0x7effc3c7ff2f037ffefc)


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


def cave_number(hud, x):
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
