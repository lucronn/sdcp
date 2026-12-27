"""Check a compiled counter reader against Pillow on all RGB colors and varied layouts."""

import argparse
from itertools import groupby
import json
from pathlib import Path
from random import Random
import sys

from PIL import Image


def pillow_glyphs(panel):
    mask = panel.convert('L').point([0] * 100 + [255] * 156)
    occupied, _ = mask.getprojection()
    for present, columns in groupby(range(mask.width), key=occupied.__getitem__):
        if present:
            group = list(columns)
            left, right = group[0], group[-1] + 1
            strip = mask.crop((left, 0, right, mask.height))
            _, top, _, bottom = strip.getbbox()
            box = left, top, right, bottom
            yield box, mask.crop(box).tobytes()


def check(reader, panel, case):
    glyphs = reader(panel.tobytes(), *panel.size)
    if glyphs is None or list(glyphs.items()) != list(pillow_glyphs(panel)):
        raise RuntimeError(f'Counter ink mismatch for {case} at {panel.size}')
    return len(glyphs)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('SOURCE', type=Path)
    source = parser.parse_args().SOURCE.resolve(strict=True)
    sys.path.insert(0, str(source))
    import mask_windows
    native = getattr(mask_windows, 'native_counter_ink', None)
    if Path(mask_windows.__file__).resolve().parent != source or native is None or native() is None:
        raise SystemExit(f'Compiled counter reader unavailable in {source}')
    reader = mask_windows.counter_ink

    # Each page fixes red and covers all (green, blue) combinations exactly once.
    page = bytearray(3 * 256 * 256)
    page[1::3] = b''.join(bytes([g]) * 256 for g in range(256))
    page[2::3] = bytes(range(256)) * 256
    for red in range(256):
        page[0::3] = bytes([red]) * (256 * 256)
        check(reader, Image.frombytes('RGB', (256, 256), bytes(page)), f'red={red}')

    # Exercise the maximum run count, both edges and the half-open bottom at 256.
    stripes = Image.new('RGB', (4095, 256))
    for x in range(0, stripes.width, 2):
        stripes.putpixel((x, 255 if x % 4 else 0), (100, 100, 100))
    check(reader, stripes, 'alternating columns')

    rng = Random(20261227)
    glyphs = 0
    cases = 512
    for i in range(cases):
        width, height = rng.randint(1, 512), rng.randint(1, 64)
        panel = Image.new('RGB', (width, height))
        for _ in range(rng.randrange(width + 1)):
            x, y = rng.randrange(width), rng.randrange(height)
            w, h = min(width - x, rng.randint(1, 8)), min(height - y, rng.randint(1, 16))
            panel.paste(Image.frombytes('RGB', (w, h), rng.randbytes(w * h * 3)), (x, y))
        glyphs += check(reader, panel, f'random case {i}')
    print(json.dumps(dict(rgb_colors=256 ** 3, random_panels=cases, random_glyphs=glyphs)))


if __name__ == '__main__':
    main()
