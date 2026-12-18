"""Read the same tile probes, stone digits and warning glyphs used on the public game pictures."""
import re
from PIL import Image, ImageChops

CAVE_DIGITS = (599736494553177912770558, 1175739584474727795162879, 1204199059604362430840574, 1204199058497166280753151, 32000977578280066352646, 1208902815507828917141244, 590162125787741240426494, 1205956111968587163427008, 599736202980303053254654, 599736204105306381221628)
CAVE_ROCKS = {'robot': (89, 130, 96), 'iron': (160, 155, 178), 'stone': (97, 105, 153), 'free': (84, 89, 118)}
CAVE_BLOCK_PROBES = ((0, 0), (0, -6), (-6, 0), (6, 0), (0, 6))
CAVE_UNREACHABLE = (80727799436046629966184448, 269152283219540626767872, 133396792205191023689728, 134584922460655127101440, 136912274804634344751104, 134567043561569262764032, 271937442086373020527493120, 1144166083063030218752, 39847370879196570860400934912, 5019573784293551122610651136, 134559666135415025303552, 4740813226947649732608, 291346381707116900012916736, 1918875026227829603834223132672, 561961568668493063389184, 590274823809837664043008, 29846226239982000104169013248)


def cave_ink(image):
    red, green, blue = image.split()
    return ImageChops.subtract(ImageChops.darker(green,blue),red).point([255 if i>35 else 0 for i in range(256)])


# The second digit of the pictured 18 on Mac frame 3848.
CAVE_EIGHT_OFFSET = 0xfeffc7c7feffc3f7fe7e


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


def cave_rock(rgb):
    red, green, blue = rgb
    if red < 48 or blue < 65:
        return None
    if green < 95 and red - green >= 6 and blue - green >= 52 and blue - red >= 37 and blue > 91:
        return 'hard'
    if 90 < red < 166 and 25 < red - green < 67 and 1 < blue - green < 20:
        return 'bonus'
    for name, (r, g, b) in CAVE_ROCKS.items():
        if abs(red - r) < 12 and abs(green - g) < 12 and abs(blue - b) < 12:
            return name
    return None


def cave_vote(center, above, left, right, below):
    center, above = cave_rock(center), cave_rock(above)
    kind = center or above
    if kind is None:
        return None
    votes = (center == kind) + (above == kind)
    for color in (left, right, below):
        votes += cave_rock(color) == kind
        if votes >= 3:
            return kind
    return None


def warning(patch):
    ink = cave_ink(patch).convert('1')
    for left, top in ((1, 1), (0, 0), (1, 0), (2, 0), (0, 1), (2, 1), (0, 2), (1, 2), (2, 2)):
        observed = ink.crop((left, top, left + 136, top + 14)).tobytes()
        for column, reference in enumerate(CAVE_UNREACHABLE):
            sampled = int.from_bytes(observed[column::17], 'big')
            tolerance = max(5, (reference.bit_count() + sampled.bit_count()) // 3)
            if (reference ^ sampled).bit_count() > tolerance:
                break
        else:
            return True
    return False
