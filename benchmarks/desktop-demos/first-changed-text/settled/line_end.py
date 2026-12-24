"""A visual condition for the changing right-hand end of a printed line."""
from reader import changed_bounds, text_band


def last_ink(pixels, width, band):
    """Rightmost pixel that differs from the right margin on its own scanline."""
    _, top, _, height = band
    edge = -1
    stride = 4 * width
    for y in range(top, top+height):
        row = pixels[y*stride:(y+1)*stride]
        paper = row[-4:] * width
        if row != paper:
            differences = int.from_bytes(row, "little") ^ int.from_bytes(paper, "little")
            edge = max(edge, (differences.bit_length()-1)//32)
    return edge


def changed_line_end(old, new, width, height):
    change = changed_bounds(old, new, width)
    if change is None or (change[2] == 1 and change[3] >= 8):
        return False
    band = text_band(new, width, height, change)
    return last_ink(old, width, band) != last_ink(new, width, band)
