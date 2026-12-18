"""Read the Asteroid Capitalist practice HUD from the final game observation."""
from collections import deque
from io import BytesIO
from itertools import product
import re

from PIL import Image, ImageChops, ImageFilter


# Lit strokes in the game's cash display, clockwise from the top, then the middle.
STROKES = ((.50, .105), (.87, .28), (.87, .73), (.50, .90),
           (.11, .73), (.11, .28), (.50, .50))
DIGITS = {pattern: str(digit) for digit, pattern in enumerate((
    '1111110', '0110000', '1101101', '1111001', '0110011',
    '1011011', '1011111', '1110000', '1111111', '1111011',
))}


# Required and possible white pixels of each printed digit, from clean public frames.
CASH_STENCILS = {
    '0': (0x1ff01ff0200820082008200820082008200820082008200830081ff01ff000000000, 0x7ffcfffefffefffffc3ffc3ffc3ffc3ffc3ffc3ffc3ffc3ffc3ffffffffffffe7ffe0000),
    '1': (0x38003c00040004000400040004000400040004000400040004000400040000000000, 0xfc00ff00ff80ff801f801f801f801f801f801f801f801f801f801f801f801f801f800000),
    '2': (0x3ff03ff0000800080008000807f01ff03fe020002000200030003ff83ff823e00000, 0xfff8fffefffeffff003f003f007f7ffffffffffefffcfc00fc00fffeffffffffffff0000),
    '3': (0x3ff03ff000080008000800081ff83ff83ff800080008000800083ff03ff03c000000, 0xfff8fffefffeffff003f003f007fffffffffffffffff003f003ffffffffffffffffe0000),
    '4': (0x2008200820082008200820083ff81ff80ff800080008000800080008000800000000, 0xf83efc3ffc3ffc3ffc3ffc3ffc7fffffffff7fff3fff003f003f003f003f003f003f0000),
    '5': (0x1ff81ff820002000200020003fe03ff00ff800080008000800083ff03ff00c000000, 0x7ffefffffffffffffc00fc00fc00fffcfffe7fff3fff003f003ffffffffffffffffe0000),
    '6': (0x1ff81ff820002000200020003fe03ff03ff820082008200830083ff01ff000000000, 0x7ffefffffffffffffc00fc00fc00fffcfffefffffffffc3ffc3fffffffffffff7ffe0000),
    '7': (0x3ff03ff0000800080008000800080008000800080008000800080008000800000000, 0xfff8fffefffeffff003f003f003f003f003f003f003f003f003f003f003f003f003f0000),
    '8': (0x1ff01ff020082008200820083ff83ff83ff820082008200830083ff01ff000000000, 0x7ff8fffefffefffffc3ffc3ffc7ffffffffffffffffffc3ffc3ffffffffffffe7ffe0000),
    '9': (0x1ff03ff820082008200820083ff83ff80ff800080008000800083ff83ff03fc00000, 0x3ff8fffcfffefffefc3ffc3ffc3fffffffff7fff3fff003f003ffffffffefffefffc0000),
}
SOLID_WHITE = bytes(255 if v >= 195 else 0 for v in range(256))
WHITE_STROKES = re.compile(bytes([255]) + b"+")
CHROMATIC = bytes(255 if value > 30 else 0 for value in range(256))


def outside_runs(spans, left, right, *, tolerance=2):
    """Separate substantial ink runs missed by a proposed horizontal reading."""
    return [(a, b) for a, b in spans if b - a >= 2
            and (b <= left - tolerance or a >= right + tolerance)]


def plain_digit(mask, span):
    column = mask.crop((span[0], 0, span[1], mask.height))
    glyph = column.crop(column.getbbox())
    width, height = glyph.size
    if 14 <= height <= 19:
        if 4 <= width <= 8:
            return '1'
        if 9 <= width <= 17:
            strokes = ((round((width - 1) * x), round((height - 1) * y)) for x, y in STROKES)
            return DIGITS.get(''.join('1' if glyph.getpixel(p) else '0' for p in strokes))
    return None


def packed_strip(mask, box):
    return int.from_bytes(mask.crop(box).convert('1', dither=0).tobytes(), 'big')


def covered_digits(ink, cover, span):
    """The visible foreground and background must fit the same printed digit."""
    left, right = span
    possible = []
    supported = False
    for digit, (core, envelope) in CASH_STENCILS.items():
        width = 7 if digit == '1' else 14
        if right - left > width + 2:
            continue
        for x in range(max(0, right - width - 1), left + 2):
            box = (x - 1, 0, x + width + 1, ink.height)
            seen, hidden = packed_strip(ink, box), packed_strip(cover, box)
            has_extra = seen & ~hidden & ~envelope
            missing = core & ~hidden & ~seen
            if has_extra.bit_count() > 2 or missing.bit_count() > 2:
                continue
            possible.append(digit)
            # A sparsely witnessed rival still prevents a claim of uniqueness.
            supported |= ((core & ~hidden & seen).bit_count() >= max(4, .28 * core.bit_count())
                          and (seen & ~hidden).bit_count() >= 12)
            break
    return tuple(possible) if supported else ()


def next_cash_position(digits, spans, total):
    # A printed 1 is narrower than the other digits. The thousands separator
    # leaves seven more pixels of space, fixing where a longer prefix must sit.
    expected = 33.5
    for index, (digit, span) in enumerate(zip(digits, spans, strict=True)):
        if not expected - 2 <= span[0] <= expected + 5:
            return None
        expected += 12 if digit == '1' else 18.8
        if total - index - 1 > 0 and (total - index - 1) % 3 == 0:
            expected += 7
    return expected


def missing_digit_widths(cover, expected):
    # With no white run in the next cell, any exposed mandatory stroke rules
    # out that candidate. Include all ten digits, including the narrow 1.
    widths = set()
    for digit, (required, _) in CASH_STENCILS.items():
        width = 7 if digit == '1' else 14
        for x in range(round(expected) - 1, round(expected) + 2):
            if x + width > cover.width:
                widths.add(width)
                break
            hidden = packed_strip(cover, (x - 1, 0, x + width + 1, cover.height))
            if (required & ~hidden).bit_count() <= 2:
                widths.add(width)
                break
    return widths


def cash_layout(digits, spans, cover, *, verify_end=True):
    count = len(digits)
    if count > 1 and digits[0] == '0' or next_cash_position(digits, spans, count) is None:
        return False
    if not verify_end:
        return True
    # Prefix spacing repeats after three digits. Any longer hidden suffix
    # requires a hidden first group in one of these three alignments.
    for extra in (1, 2, 3):
        position = next_cash_position(digits, spans, count + extra)
        if position is None:
            continue
        positions = {position}
        for _ in range(extra):
            positions = {x + (12 if width == 7 else 18.8)
                         for x in positions for width in missing_digit_widths(cover, x)}
            if not positions:
                break
        if positions:
            return False
    return True


def cash_readings(mask, cover=None, *, verify_end=True):
    # The first glyph is the dollar sign. Menus supply a pre-isolated line
    # and the HUD supplies the colored paint mask over its printed money field.
    spans = [m.span() for m in re.finditer(rb'\x01+', bytes(mask.getprojection()[0]))]
    if (len(spans) < 2 or not 3 <= spans[0][0] <= 6 or not 15 <= spans[0][1] - spans[0][0] <= 19
            or not 29 <= spans[1][0] <= 39):
        return ()
    digits = spans[1:]
    nearby = (max(0, digits[0][0] - 8), 0, min(mask.width, digits[-1][1] + 30), mask.height)
    if cover is None or not cover.crop(nearby).getbbox():
        if spans[1][0] > 37:
            return ()
        reading = []
        previous_end = digits[0][0]
        for span in digits:
            if span[0] - previous_end > 14:
                if cover is not None and outside_runs(digits, digits[0][0], previous_end):
                    return ()
                break
            digit = plain_digit(mask, span)
            if digit is None:
                return ()
            reading.append(digit)
            previous_end = span[1]
        return (int(''.join(reading)),) if reading else ()

    # JPEG color fringes at the edge of a crossing sprite also lack reliable ink.
    cover = cover.filter(ImageFilter.MaxFilter(3))
    choices = []
    combinations = 1
    for left, right in digits:
        if cover.crop((left - 3, 0, right + 3, mask.height)).getbbox():
            options = covered_digits(mask, cover, (left, right))
        else:
            digit = plain_digit(mask, (left, right))
            options = (digit,) if digit is not None else ()
        combinations *= len(options)
        if not 1 <= combinations <= 64:
            return ()
        choices.append(options)
    values = tuple(sorted(int(''.join(word)) for word in product(*choices)
                          if cash_layout(word, digits, cover, verify_end=verify_end)))
    return values if len(values) <= 12 else ()


def cash_from_digits(mask):
    values = cash_readings(mask)
    return values[0] if len(values) == 1 else None


def ink_over_color(strip, cover):
    """Test whether the same colored field continues behind several opaque white strokes."""
    pixels = strip.load()
    tinted = cover.load()
    width, height = strip.size
    red, green, blue = strip.split()
    neutral = ImageChops.darker(ImageChops.darker(red, green), blue)
    white = neutral.point(SOLID_WHITE).tobytes()
    witnesses = []
    for axis in (0, 1):
        for i in range((height, width)[axis]):
            line = white[i*width:(i+1)*width] if axis == 0 else white[i::width]
            for match in WHITE_STROKES.finditer(line):
                left, right = match.span()
                if not 2 <= right-left <= 9 or left < 2 or right+1 >= len(line):
                    continue
                a, b = ((left-2, i), (right+1, i)) if axis == 0 else ((i, left-2), (i, right+1))
                if not tinted[a] or not tinted[b]:
                    continue
                c, d = pixels[a], pixels[b]
                if max(abs(x-y) for x, y in zip(c, d)) <= 22:
                    witnesses.append((i, c))
    if len({i for i, _ in witnesses}) < 3:
        return False
    # A second hue could be in front of the number even when the first is behind it.
    # Compare chroma independent of intensity in this bounded crop.
    for a, b, i, j in ((red, green, 0, 1), (green, blue, 1, 2)):
        family = [c[i]-c[j] for _, c in witnesses]
        delta = ImageChops.subtract(a, b, offset=128)
        histogram = delta.histogram(cover)
        if sum(histogram[:max(0, 128+min(family)-27)]) or sum(histogram[min(256, 128+max(family)+28):]):
            return False
    return True


def complete_cash_on_paper(ink):
    """Match every glyph directly to its measured envelope on legible colored paper."""
    spans = [m.span() for m in re.finditer(rb'\x01+', bytes(ink.getprojection()[0]))]
    if (len(spans) < 2 or not 3 <= spans[0][0] <= 6 or not 15 <= spans[0][1]-spans[0][0] <= 19
            or not 29 <= spans[1][0] <= 37):
        return ()
    empty = Image.new('L', ink.size)
    digits = []
    for span in spans[1:]:
        options = covered_digits(ink, empty, span)
        digit = plain_digit(ink, span)
        if digit is None or digit not in options:
            return ()
        # A narrow 1 can share the visible strokes of a partly covered 7.
        # On clear paper require its witnessed full width as well.
        options = tuple(o for o in options if abs((7 if o=='1' else 14)-(span[1]-span[0])) <= 2)
        if options != (digit,):
            return ()
        digits.append(digit)
    return (int(''.join(digits)),) if cash_layout(digits, spans[1:], empty) else ()


def read_panel(panel):
    red, green, blue = panel.split()
    ink = ImageChops.darker(ImageChops.darker(red, green), blue).point(lambda v: 255 if v >= 176 else 0)
    # Require the printed dollar sign before treating a blank row of ships as zero.
    mark = ((585, 17), (597, 17), (585, 20), (591, 20), (591, 24), (597, 27), (585, 30))
    if any(not ink.getpixel(p) for p in mark) or ink.getpixel((597, 20)) or ink.getpixel((585, 27)):
        return {}
    hull = ImageChops.darker(
        ImageChops.subtract(green, red).point(lambda v: 255 if v > 20 else 0),
        ImageChops.subtract(green, blue).point(lambda v: 255 if v > 37 else 0),
    )
    slots = []
    for index in range(8):
        x = round(24 + index * 200 / 3)
        green_core = hull.crop((x - 5, 19, x + 6, 32)).histogram()[255]
        white_rim = ink.crop((x - 13, 22, x + 14, 34)).histogram()[255]
        slots.append(green_core >= 24 and white_rim >= 16)
    # A gap can be an overlapping game sprite. Leave the count unknown in that case.
    ships = sum(slots) if slots == sorted(slots, reverse=True) else None
    box = (579, 14, 745, 33)
    r, g, b = (channel.crop(box) for channel in (red, green, blue))
    high = ImageChops.lighter(ImageChops.lighter(r, g), b)
    low = ImageChops.darker(ImageChops.darker(r, g), b)
    cover = ImageChops.subtract(high, low).point(CHROMATIC)
    cash_ink = ink.crop(box)
    values = cash_readings(cash_ink, cover)
    visible = ()
    if len(values) != 1 and cover.getbbox():
        visible = complete_cash_on_paper(cash_ink)
        if visible and (not values or visible[0] in values) and ink_over_color(panel.crop(box), cover):
            values = visible
    result = {'cash': values[0] if len(values) == 1 else None, 'ships': ships}
    if len(values) > 1:
        result['cash_candidates'] = list(values)
    if result['cash'] is None and visible:
        result['cash_if_uncovered'] = visible[0]
        if not values:
            prefixes = cash_readings(cash_ink, cover, verify_end=False)
            if prefixes:
                result['cash_prefix_candidates'] = list(prefixes)
    return result


def pictured_panel(jpeg):
    """Read the pictured flight HUD at its native size or normalize a different viewport."""
    with Image.open(BytesIO(jpeg)) as frame:
        scale = frame.width / 1600
        if scale == 1:
            box = (0, 0, 750, 45)
            if frame.format == 'JPEG':
                try:
                    from jpeg_rows import read_rectangle
                except ImportError:
                    pass
                else:
                    panel = read_rectangle(jpeg, *frame.size, 1, box)
                    if panel is not None:
                        return panel
            return frame.crop(box).convert('RGB')
        return frame.convert('RGB').resize((750, 45), Image.Resampling.BILINEAR,
                                            (0, 0, 750 * scale, 45 * scale))


def recorded_panel(movie, end, frame_bytes):
    movie.seek(end - frame_bytes)
    return pictured_panel(movie.read(frame_bytes))


def read_flight_menu(jpeg):
    """Recognize the opening and end cards from their title, Play label and body text."""
    with Image.open(BytesIO(jpeg)) as frame:
        width, height = frame.size
        size = (256, round(height * 256 / width))
        if size[1] < 110:
            return {}
        ink = (
            frame.convert('L')
            .resize(size, Image.Resampling.BILINEAR)
            .point(lambda v: 255 if v > 155 else 0)
        )

        def lit_pixels(box):
            return ink.crop(box).histogram()[255]

        if lit_pixels((44, 6, 213, 21)) < 275 or not 20 <= lit_pixels((114, 95, 143, 105)) <= 90:
            return {}
        if lit_pixels((34, 32, 222, 52)) >= 170:
            return {'menu': True}
        banner = ink.crop((87, 46, 170, 53))
        letters = banner.getbbox()
        if not letters or letters[2] - letters[0] < 52 or banner.histogram()[255] < 14:
            return {}
        # The centered amount shifts the dollar sign when its digit count changes.
        scale = width / 1600
        patch = frame.convert('RGB').resize(
            (560, 27), Image.Resampling.BILINEAR, tuple(v * scale for v in (520, 347, 1080, 374))
        )
    red, green, blue = patch.split()
    luminance = ImageChops.darker(red, ImageChops.darker(green, blue))
    amounts = set()
    # Resized JPEGs soften thin strokes. Accept only compatible decodings.
    for level in (150, 176):
        mask = luminance.point(lambda v: 255 if v >= level else 0)
        spans = [m.span() for m in re.finditer(rb'\x01+', bytes(mask.getprojection()[0]))]
        for i, (left, right) in enumerate(spans[:-1]):
            if not 15 <= right - left <= 19:
                continue
            end = spans[i + 1][1]
            for start, stop in spans[i + 2 :]:
                if start - end > 14:
                    break
                end = stop
            if abs((left + end) / 2 - mask.width / 2) > 4:
                continue
            amount = cash_from_digits(mask.crop((left - 4, 0, end + 2, mask.height)))
            if amount is not None:
                amounts.add(amount)
    return {'menu': True, 'result_cash': amounts.pop() if len(amounts) == 1 else None}


def bracketed_cash(rows, index=2):
    """Resolve a damaged HUD from visible alternatives and two confirmed balances in one life."""
    before, left = rows[:2]
    right, after = rows[-2:]
    middle = rows[index]
    options = middle.get('cash_candidates') or middle.get('cash_prefix_candidates') or []
    if (not isinstance(options, (list,tuple)) or len(options) > 12
            or any(type(n) is not int or n < 0 for n in options) or middle.get('cash') is not None):
        return None
    if any(row.get('menu') or row.get('tool') == 'click' or (row.get('previous') or {}).get('ok') is False
           or (row.get('previous') or {}).get('dropped') for row in rows):
        return None
    ships = middle.get('ships')
    if type(ships) is not int or ships <= 0 or any(row.get('ships') != ships for row in rows):
        return None
    if any(a.get('frame') is None or b.get('frame') is None or b['frame'] - a['frame'] != 4
           or not 0 < b['seconds'] - a['seconds'] <= .21 for a, b in zip(rows, rows[1:])):
        return None
    limits = [row.get('cash') for row in (before, left, right, after)]
    if any(type(amount) is not int or amount < 0 for amount in limits) or limits != sorted(limits):
        return None
    # Even the widest pair of witnesses must eliminate every other reading.
    # The surviving value must also fit between the nearest two observations.
    if middle.get('cash_prefix_candidates') and options:
        # A hidden additional digit would exceed this bound, even if it was a 1.
        if limits[-1] >= 10 ** min(len(str(v)) for v in options):
            options = []
    possible = [value for value in options if limits[0] <= value <= limits[3]]
    if not possible and limits[0] == limits[3] == middle.get('cash_if_uncovered'):
        possible = [limits[0]]
    if len(possible) != 1 or not limits[1] <= possible[0] <= limits[2]:
        return None
    return dict(frame=middle['frame'], cash=possible[0], candidates=options,
                complete_ink=middle.get('cash_if_uncovered'),
                witnessed_frames=[before['frame'], left['frame'], right['frame'], after['frame']],
                bounding_balances=limits)


def confirmed_flight_earnings(samples):
    """Use the end-card receipt, or the last corroborated high balance for an open game."""
    legs = []
    readings = []
    cards = []
    menu_before = in_menu = False

    def finish():
        if not readings:
            return
        balances = []
        for a, b in zip(readings, readings[1:]):
            if (
                0 < b['seconds'] - a['seconds'] <= 0.8
                and a['cash'] == b['cash']
                and (not balances or balances[-1] != b['cash'])
            ):
                balances.append(b['cash'])
        opening = readings[:2]
        started = (
            len(opening) == 2
            and all(r['cash'] == 0 and r['ships'] == 8 for r in opening)
            and 0 < opening[1]['seconds'] - opening[0]['seconds'] <= 0.8
        )
        peak = max(balances, default=None)
        card = None
        if cards:
            amount = cards[0]['result_cash']
            last_hud = readings[-1]
            matches_last_hud = (
                last_hud['cash'] == amount and 0 < cards[0]['seconds'] - last_hud['seconds'] <= 0.8
            )
            if all(row['result_cash'] == amount for row in cards) and (
                len(cards) >= 2 or amount == peak or matches_last_hud
            ):
                card = amount
        consistent = all(b >= a for a, b in zip(balances, balances[1:]))
        reliable = (
            started
            and peak is not None
            and consistent
            and (not cards or (card is not None and card >= peak))
        )
        legs.append(
            dict(
                first_s=readings[0]['seconds'],
                last_s=readings[-1]['seconds'],
                confirmed_peak=peak,
                result_cash=card,
                started_at_zero=started,
                menu_before=menu_before,
                reliable=reliable,
            )
        )

    reconciled = []
    window = deque(maxlen=10)
    for row in samples:
        window.append(row)
        if (len(window) >= 5 and type(window[-1].get('cash')) is int
                and type(window[-2].get('cash')) is int and window[-3].get('cash') is None):
            evidence = list(window)
            j = len(evidence) - 3
            while j >= 0 and evidence[j].get('cash') is None:
                j -= 1
            if j >= 1:
                evidence = evidence[j-1:]
                for index in range(2, len(evidence)-2):
                    receipt = bracketed_cash(evidence, index)
                    if receipt:
                        reconciled.append(receipt)
        if row.get('menu'):
            in_menu = True
            if type(row.get('result_cash')) is int:
                cards.append(row)
        elif type(row.get('cash')) is int and type(row.get('ships')) is int:
            if in_menu:
                finish()
                readings.clear()
                cards.clear()
                menu_before, in_menu = True, False
            readings.append(row)
    finish()
    confirmed = bool(legs) and all(leg['reliable'] for leg in legs)
    total = (
        sum(
            leg['result_cash'] if leg['result_cash'] is not None else leg['confirmed_peak']
            for leg in legs
        )
        if confirmed
        else None
    )
    return dict(
        legs=legs,
        confirmed_restarts=sum(leg['menu_before'] and leg['started_at_zero'] for leg in legs[1:]),
        confirmed_dollars=total,
        reconciled_cash_readings=reconciled,
    )


def hud_timeline(run, turns):
    """Read each legible decision frame after gameplay has finished."""
    samples = []
    last_end = 0
    with (run / 'observations.mjpeg').open('rb') as movie:
        size = movie.seek(0, 2)
        for turn in turns:
            if not turn.get('seen_frames'):
                continue
            end = turn.get('movie_end_bytes', 0)
            frame_bytes = turn.get('last_frame_bytes', 0)
            if end <= last_end or not 0 < frame_bytes <= end <= size:
                continue
            last_end = end
            try:
                reading = read_panel(recorded_panel(movie, end, frame_bytes))
            except (OSError, ValueError):
                continue
            if type(reading.get('cash')) is int and type(reading.get('ships')) is int:
                samples.append({'seconds': turn['seconds'], **reading})
    return samples


def ship_losses(samples):
    """Mark the first of two consecutive readings that confirm a lower life count."""
    losses = []
    stable = None
    pending = None
    previous_time = None
    for sample in samples:
        timestamp = sample['seconds']
        if previous_time is None or not 0 < timestamp - previous_time <= 1.05:
            stable = None
            pending = sample
        elif sample['ships'] != pending['ships']:
            pending = sample
        else:
            if stable is not None and sample['ships'] < stable:
                losses.append({'seconds': pending['seconds'], 'before': stable, 'after': sample['ships']})
            stable = sample['ships']
        previous_time = timestamp
    return losses


def save_final_hud(run, frame_bytes):
    """Use this run's frame spool, independent of the shared dashboard."""
    if not frame_bytes:
        return {}
    with (run / 'observations.mjpeg').open('rb') as movie:
        end = movie.seek(0, 2)
        if not 0 < frame_bytes <= end:
            return {}
        panel = recorded_panel(movie, end, frame_bytes)
    panel.save(run / 'final-hud.png')
    return read_panel(panel)
