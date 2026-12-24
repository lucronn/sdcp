"""Recover hidden parts of a moving, binary screen strip from earlier visible pixels."""
from dataclasses import dataclass


@dataclass(frozen=True)
class Strip:
    seconds: float
    width: int
    marks: int       # Bit x is the classification at horizontal position x.
    visible: int     # A zero bit means that position cannot supply evidence.

    def hide(self, mask):
        return Strip(self.seconds, self.width, self.marks & ~mask, self.visible & ~mask)


def shifted(bits, offset):
    return bits << offset if offset >= 0 else bits >> -offset


def displacement(old, current, limit):
    """Align on mutually exposed marks outside the occlusion, rejecting close ties."""
    width = current.width - 2 * limit
    if width < 32:
        return None
    interior = ((1 << width) - 1) << limit
    exposed = interior & current.visible
    scores = []
    for dx in range(-limit, limit + 1):
        valid = exposed & shifted(old.visible, dx)
        count = valid.bit_count()
        foreground = (valid & current.marks).bit_count()
        if count < width / 2 or min(foreground, count - foreground) < 8:
            continue
        errors = (valid & (shifted(old.marks, dx) ^ current.marks)).bit_count()
        scores.append((errors / count, dx))
    if len(scores) < 2:
        return None
    scores.sort()
    (error, best), (second, _) = scores[:2]
    if error > .012 or second - error < .002:
        return None
    return best


def recover(current, history, mask, limit):
    """Return known foreground, known background and the accepted source translations."""
    if mask <= 0 or mask.bit_length() > current.width or mask & current.visible or limit < 1:
        raise ValueError('Expected a hidden band inside the current strip and a positive search radius')
    earlier = {}
    for sample in history:
        if sample.width == current.width and 0 < current.seconds - sample.seconds <= .81:
            earlier[sample.seconds] = sample
    once = [0, 0]
    twice = [0, 0]
    shifts = []
    for stamp in sorted(earlier, reverse=True)[:4]:
        sample = earlier[stamp]
        dx = displacement(sample, current, limit)
        if dx is None:
            continue
        shifts.append((stamp, dx))
        for label, bits in enumerate((~sample.marks, sample.marks)):
            exposed = sample.visible & bits
            # Leave a one-pixel guard on either side of a mark or an unknown pixel.
            consistent = shifted(exposed & (exposed >> 1) & (exposed << 1), dx) & mask
            twice[label] |= once[label] & consistent
            once[label] |= consistent
    return twice[1] & ~once[0], twice[0] & ~once[1], shifts
