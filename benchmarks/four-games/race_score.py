"""Read the Off Line score from its normalized, 256-pixel public playfield."""
from PIL import Image, ImageChops

from race_digits import CARD_DIGITS, HUD_DIGITS

_LINE_THRESHOLDS = {t: bytes(255 if value > t else 0 for value in range(256))
                    for t in (2, 10, 50, 52)}
_SUPPORTED_COLUMN = bytes(255 if value >= 191 else 0 for value in range(256))


def _shape(slot):
    strength = slot.getextrema()[1]
    if strength < 54:
        return None
    ink = slot.point(lambda v: 255 if v >= .28 * strength else 0)
    bounds = ink.getbbox()
    if bounds is None or bounds[3] - bounds[1] < 7 or bounds[2] - bounds[0] < 2:
        return None
    glyph = slot.crop(bounds).resize((8, 12), Image.Resampling.BILINEAR)
    shape = 0
    for level in (.25, .5, .72):
        plane = glyph.point(lambda v: 255 if v >= level * strength else 0)
        shape = (shape << 96) | int.from_bytes(plane.convert('1').tobytes(), 'big')
    return shape


def _digits(strip, references):
    number = 0
    seen = False
    for x in range(0, strip.width, 9):
        slot = strip.crop((x, 0, x + 9, strip.height))
        if slot.getextrema()[1] < 54:
            if strip.crop((x, 0, strip.width, strip.height)).getextrema()[1] >= 54:
                return None
            break
        shape = _shape(slot)
        if shape is None:
            return None
        matches = sorted((min((shape ^ ref).bit_count() for ref in group), digit)
                         for digit, group in enumerate(references))
        if matches[0][0] > 65 or matches[1][0] - matches[0][0] < 6:
            return None
        number = 10 * number + matches[0][1]
        seen = True
    return number if seen else None


def read_race_score(board):
    """Return (screen, score). An unreadable number remains unknown."""
    if board is None or board.size != (256, 256):
        return 'unknown', None
    red, _, blue = board.convert('RGB').split()
    ink = ImageChops.subtract(blue, red)
    if sum(ink.crop((30, 8, 226, 50)).histogram()[81:]) > 500:
        prefix = ink.crop((97, 87, 144, 103))
        if sum(prefix.histogram()[55:]) < 90:
            return 'menu', None
        return 'menu', _digits(ink.crop((148, 87, 202, 103)), CARD_DIGITS)
    return 'racing', _digits(ink.crop((10, 8, 64, 24)), HUD_DIGITS)


def read_racing_line(board):
    """Read the stripe on a racing picture with at least 12 of 16 sampled rows in agreement."""
    if board is None or board.size != (256, 256):
        return None
    band = board.crop((0, 48, 256, 144)).resize((256, 16), Image.Resampling.NEAREST)
    red, green, blue = band.convert('RGB').split()

    def above(first, second, threshold):
        return ImageChops.subtract(first, second).point(_LINE_THRESHOLDS[threshold])

    green_ink = ImageChops.darker(above(green, red, 10), above(green, blue, 50))
    purple_ink = ImageChops.darker(above(blue, green, 52), above(red, green, 2))
    result = None
    for color, mask in (('green', green_ink), ('purple', purple_ink)):
        columns = mask.resize((256, 1), Image.Resampling.BOX).point(_SUPPORTED_COLUMN)
        box = columns.getbbox()
        if box:
            if result or box[2] - box[0] > 8 or columns.crop(box).getextrema()[0] == 0:
                return None
            result = color
    return result


def summarize_racing_line(turns):
    """Count sampled racing pictures. Older ledgers carry no stripe measurements."""
    has_readings = False
    counts = dict(green=0, purple=0, unread_racing=0, menus=0, unread_screen=0)
    for turn in turns:
        has_readings = has_readings or 'race_line' in turn
        screen, line = turn.get('race_screen'), turn.get('race_line')
        if screen == 'racing':
            key = line if line in ('green', 'purple') else 'unread_racing'
        else:
            key = 'menus' if screen == 'menu' else 'unread_screen'
        counts[key] += 1
    if not has_readings:
        return None
    read = counts['green'] + counts['purple']
    return dict(**counts, green_fraction=counts['green'] / read if read else None)


class RaceScores:
    """Corroborate HUD progression and result cards across successive races."""
    def __init__(self):
        self.cards = []
        self.finished_hud = []
        self.confirmed = self.previous = self.menu_start = None
        self.on_menu = True
        self.peak = None

    def observe(self, frame, screen, value):
        """Return True only when this original picture becomes the preferred peak."""
        if screen == 'menu':
            if not self.on_menu:
                self.cards.append(None)
                self.finished_hud.append(self.confirmed)
                self.menu_start = frame
            self.on_menu = True
            self.confirmed = self.previous = None
            if not self.cards or self.cards[-1] is not None or value is None:
                return False
            last = self.finished_hud[-1]
            if last is not None and not last[1] <= value <= last[1] + self.menu_start - last[0] + 1:
                return False
            self.cards[-1] = value
        elif screen == 'racing':
            self.on_menu = False
            if value is None:
                return False
            previous = self.previous
            self.previous = (frame, value)
            if previous is None:
                return False
            gap = frame - previous[0]
            if not (0 < gap <= 20 and 0 <= value - previous[1] <= 1 + gap):
                return False
            last = self.confirmed
            if last is not None and not 0 <= value - last[1] <= frame - last[0] + 1:
                return False
            self.confirmed = (frame, value)
        else:
            return False
        if (self.peak is None or value > self.peak['score'] or
                value == self.peak['score'] and screen == 'menu' and self.peak['screen'] != 'menu'):
            self.peak = dict(frame=frame, screen=screen, score=value)
            return True
        return False

    def summary(self):
        return dict(completed_scores=self.cards.copy(),
                    completed_hud_peaks=[r[1] if r else None for r in self.finished_hud],
                    ongoing_score=self.confirmed[1] if self.confirmed else None,
                    ongoing_through_frame=self.confirmed[0] if self.confirmed else None,
                    best_visible=self.peak['score'] if self.peak else None)


def summarize_races(samples):
    scores = RaceScores()
    for frame, screen, value in samples:
        scores.observe(frame, screen, value)
    return scores.summary()
