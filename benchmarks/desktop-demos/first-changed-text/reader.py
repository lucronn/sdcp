"""Verbatim native pixel functions from the SDCP change watch."""


def slice_rgba(pixels, width, box):
    x, y, w, h = box
    stride = width * 4
    return b"".join(pixels[i:i + 4*w] for i in range(y*stride + 4*x, (y+h)*stride + 4*x, stride))


def trailing_stroke(pixels, width, top, rows, column, y, height):
    """Return ink and paper for a solid vertical stroke with a blank right margin."""
    stride = 4 * width
    corner = (top + 1) * stride
    paper = pixels[corner-4:corner]
    start = (y * width + column) * 4
    ink = pixels[start:start+4]
    if ink == paper:
        return None
    tail = paper * (width - column - 1)
    for row in range(top, top + rows):
        pos = (row * width + column) * 4
        if pixels[pos:pos+4] != (ink if y <= row < y+height else paper):
            return None
        if pixels[pos+4:(row+1)*stride] != tail:
            return None
    return ink, paper


def changed_bounds(old, new, width, search=None):
    """Find all changed RGBA pixels within the supplied local rectangle."""
    if search is None and old == new:
        return None
    stride = 4 * width
    x, y, w, h = search or (0, 0, width, len(new) // stride)
    left, top, right, bottom = x + w, y + h, x, y
    for row in range(y, y + h):
        start = row * stride + x * 4
        end = start + w * 4
        a, b = old[start:end], new[start:end]
        if a == b:
            continue
        top, bottom = min(top, row), row + 1
        if left != x or right != x + w:
            # Each 32 bits represents one RGBA pixel in source order.
            bits = int.from_bytes(a, 'little') ^ int.from_bytes(b, 'little')
            left = min(left, x + ((bits & -bits).bit_length() - 1) // 32)
            right = max(right, x + (bits.bit_length() + 31) // 32)
    if bottom > top:
        return left, top, right - left, bottom - top
    return None


def text_band(pixels, width, height, change):
    """Retain whole lines around a verified edit, using only its current RGBA field."""
    _, top, _, changed_height = change
    bottom = top + changed_height
    stride = 4 * width

    def edge(rows, default, offset):
        previous = None
        repeats = 0
        for row in rows:
            line = pixels[row * stride:(row + 1) * stride]
            repeats = repeats + 1 if line == previous else 1
            if repeats == 9:
                return row + offset
            previous = line
        return default

    # Everything outside the tight bounds matched the anchor. Nine identical
    # scanlines separate text bands. Leave the nearest three as OCR margin.
    first = edge(range(top - 1, -1, -1), 0, 6)
    end = edge(range(bottom, height), height, -5)
    return 0, first, width, end - first


def moving_end_stroke(before, after, width, band, change):
    """Locate a solid stroke that moved across a separate edit on an otherwise blank tail."""
    x, y, w, h = change
    _, top, _, rows = band
    right = x + w - 1
    if w < 3 or h < 8 or x == 0 or right + 1 >= width or y <= top or y + h >= top + rows:
        return None
    for old, new in ((x, right), (right, x)):
        colors = trailing_stroke(before, width, top, rows, old, y, h)
        if colors is None or trailing_stroke(after, width, top, rows, new, y, h) != colors:
            continue
        # A lone moving line provides no evidence of a separate text edit.
        for row in range(y, y + h):
            start, end = (row*width + x+1)*4, (row*width + right)*4
            if before[start:end] != after[start:end]:
                return old, new
    return None
