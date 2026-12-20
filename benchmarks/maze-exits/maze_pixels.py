"""Read the public maze's rendered tiles and four HUD counters with Pillow."""
from collections import deque
from datetime import date
from pathlib import Path
import re

from PIL import Image, ImageChops

WIDTH, HEIGHT = 30, 20
DIGITS = (
    0x78e6878181818187e678, 0x78f818181818181818ff, 0x3c42030302061c3860ff,
    0x3e4203021c060301837c, 0x61e26264646ff06061f, 0x7e4040407e43010103fc,
    0x1f70e080fee78181e77e, 0xff0106060e0808181010, 0x7e87818778878181877e,
    0x78868787877907060ef0,
)


def mask(channel, limit):
    return channel.point([255 if i > limit else 0 for i in range(256)])


def number(ink, boxes):
    if not 1 <= len(boxes) <= 5:
        raise ValueError('Incomplete HUD number')
    value = 0
    for box in boxes:
        glyph = ink.crop(box).resize((8, 10), Image.Resampling.BILINEAR)
        bits = int.from_bytes(mask(glyph, 127).convert('1').tobytes(), 'big')
        errors = sorted(((bits ^ shape).bit_count(), i) for i, shape in enumerate(DIGITS))
        if errors[0][0] > 13 or errors[1][0] - errors[0][0] < 2:
            raise ValueError('Ambiguous pictured digit')
        value = 10 * value + errors[0][1]
    return value


def printed_date(path):
    with Image.open(path) as source:
        area = source.crop((source.width // 2, 0, source.width, round(source.height * .04)))
    ink = area.convert("L").point(lambda v: 255 if v >= 100 else 0)
    spans = [m.span() for m in re.finditer(rb"\x01+", bytes(ink.getprojection()[0]))]
    assert len(spans) == 17 and spans[9][0] - spans[8][1] >= spans[9][1] - spans[9][0]
    digits = []
    for lo, hi in spans[-8:]:
        stripe = ink.crop((lo, 0, hi, ink.height))
        digits.append(str(number(stripe, [stripe.getbbox()])))
    year, month, day = "".join(digits[:4]), "".join(digits[4:6]), "".join(digits[6:])
    return date.fromisoformat("-".join((year, month, day))).isoformat()


def counters(image):
    width, height = image.size
    ink = mask(image.crop((0, 0, width, max(1, round(.04 * height)))).convert('L'), 99)
    boxes = []
    for span in re.finditer(rb'\x01+', bytes(ink.getprojection()[0])):
        x, end = span.span()
        _, y, _, bottom = ink.crop((x, 0, end, ink.height)).getbbox()
        boxes.append((x, y, end, bottom))
    height = max(bottom - top for _, top, _, bottom in boxes)
    fields = [[]]
    for left, top, right, bottom in boxes:
        if bottom - top >= .9 * height and right - left <= .25 * height:
            fields.append([])
            if len(fields) == 5:
                break
        else:
            fields[-1].append((left, top, right, bottom))
    if len(fields) != 5 or len(fields[0]) not in (12, 13) or number(ink, fields[0][-2:]) != 50:
        raise ValueError('Unrecognized maze HUD')
    return dict(battery=number(ink, fields[0][8:-3]), nutrients=number(ink, fields[1][10:]),
                floor=number(ink, fields[2][6:]), score=number(ink, fields[3][6:]))


def read_picture(path: Path):
    with Image.open(path) as source:
        image = source.convert('RGB')
        width, height = image.size
        size = min(height / (HEIGHT + 2), width / WIDTH)
        left, top = (width - WIDTH * size) / 2, (height - HEIGHT * size) / 2
        board = image.resize((24 * WIDTH, 24 * HEIGHT), Image.Resampling.BILINEAR,
                             box=(left, top, left + WIDTH * size, top + HEIGHT * size))
        hud = counters(image)
    red, green, blue = board.split()
    subtract, both = ImageChops.subtract, ImageChops.darker
    gb, br, rg = subtract(green, blue), subtract(blue, red), subtract(red, green)
    colors = (both(mask(red, 140), mask(gb, 65)), both(mask(rg, 45), mask(gb, 35)),
              both(mask(red, 133), mask(br, 10)), both(mask(green, 63), mask(br, 21)),
              mask(blue, 30), both(mask(rg, 33), mask(subtract(blue, green), 10)))
    levels = [color.resize((WIDTH, HEIGHT), Image.Resampling.BOX).tobytes() for color in colors]
    yellow, orange = levels[:2]
    players = sorted(((level, i) for i, level in enumerate(yellow) if level >= 8 and orange[i] < 12),
                     reverse=True)
    if not players or len(players) > 1 and players[0][0] < 1.5 * players[1][0]:
        raise ValueError('Ambiguous player')
    cells = []
    for i, (battery, stair, wall, floor, flower) in enumerate(zip(*levels[1:])):
        if i == players[0][1]:
            cells.append('@')
        elif flower >= 12:
            cells.append('f')
        elif battery > 13:
            cells.append('b')
        elif stair > 23:
            cells.append('>')
        elif wall > 65 or floor <= 170:
            cells.append('#')
        else:
            cells.append('.')
    if cells.count('>') != 1:
        raise ValueError('Ambiguous stairs')
    return ''.join(cells), hud


def walking_distances(board):
    start = board.index('@')
    distances, pending = {start: 0}, deque([start])
    while pending:
        cell = pending.popleft()
        if board[cell] == '>':
            continue  # Crossing the stairs ends this room.
        for dest in (cell - WIDTH, cell + WIDTH, cell - 1, cell + 1):
            if (0 <= dest < len(board) and abs(dest % WIDTH - cell % WIDTH) <= 1
                    and board[dest] != '#' and dest not in distances):
                distances[dest] = distances[cell] + 1
                pending.append(dest)
    return {label: min((d for i, d in distances.items() if board[i] == tile), default=None)
            for tile, label in [('>', 'stairs'), ('b', 'battery'), ('f', 'flower')]}


def stationary_exit_charge(board, charge):
    """Best charge at the stairs using only pictured stationary batteries, once each."""
    start = board.index('@')
    batteries = {cell: 1 << i for i, cell in enumerate(j for j, tile in enumerate(board) if tile == 'b')}
    pending = deque([(start, 0, charge)])
    seen = {(start, 0): charge}
    best = -1
    while pending:
        cell, used, remaining = pending.popleft()
        if remaining < seen[cell, used]:
            continue
        for dest in (cell - WIDTH, cell + WIDTH, cell - 1, cell + 1):
            if not 0 <= dest < len(board) or abs(dest % WIDTH - cell % WIDTH) > 1 or board[dest] == '#':
                continue
            pickup = batteries.get(dest, 0)
            after = min(49, remaining + 5) if pickup and not used & pickup else remaining - 1
            if board[dest] == '>':
                best = max(best, after)
                continue
            state = (dest, used | pickup)
            if after > 0 and after > seen.get(state, -1):
                seen[state] = after
                pending.append((*state, after))
    return best
