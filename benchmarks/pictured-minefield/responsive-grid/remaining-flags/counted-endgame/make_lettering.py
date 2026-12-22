"""Build the portable 'Flags left:' lettering from the original Courier Prime Regular."""
from argparse import ArgumentParser
from base64 import b85encode
from hashlib import sha256
import json
from pathlib import Path
from textwrap import wrap
from zlib import compress

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SOURCE = "72f793376f8e2841656bf21d77a5de010f2929bd6956a22ee848ad0c7eb978af"
LABEL = "Flagsleft:"


def lettering(path):
    if sha256(path.read_bytes()).hexdigest() != SOURCE:
        raise ValueError("Expected the pinned Courier Prime Regular font")
    glyphs = {ch: set() for ch in LABEL}
    for size in range(14, 27, 2):
        font = ImageFont.truetype(str(path), size)
        for char, values in glyphs.items():
            canvas = Image.new("L", (40, 40))
            ImageDraw.Draw(canvas).text((2, 0), char, fill=255, font=font)
            for threshold in (74, 100, 130):
                ink = np.asarray(canvas) > threshold
                rows, cols = np.nonzero(ink)
                tight = ink[rows.min():rows.max()+1, cols.min():cols.max()+1]
                thumb = Image.fromarray(tight.astype(np.uint8)*255).resize((16, 20), Image.Resampling.BOX)
                mask = int.from_bytes(np.packbits(np.asarray(thumb) >= 112).tobytes(), "big")
                values.add((format(mask, "x"), tight.shape[1]/tight.shape[0]))
    raw = json.dumps({ch: sorted(forms) for ch, forms in glyphs.items()}, sort_keys=True, separators=(",", ":"))
    return b85encode(compress(raw.encode(), 9)).decode()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("font", type=Path)
    opts = cli.parse_args()
    print("SERIF_FLAG_LETTERING = (")
    for line in wrap(lettering(opts.font), 90, break_on_hyphens=False):
        print("    " + repr(line))
    print(")")
