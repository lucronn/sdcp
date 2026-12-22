"""Check the footer reader on moved and resized copies of original camera images."""

import json
from io import BytesIO
from pathlib import Path
import tarfile

import numpy as np
from PIL import Image

from minefield import Grid, flag_button, opening_grid

HERE = Path(__file__).resolve().parent


def check():
    diagnostic = HERE.parent / "flag-finish"
    raw = json.loads((diagnostic / "result.json").read_bytes())["timeline"]
    with tarfile.open(diagnostic / "first/game.tar.gz") as archive:
        controls = [Image.open(BytesIO(archive.extractfile(
            "pictures/" + row["picture"] + ".jpg").read())).convert("RGB") for row in raw[:3]]
    opening = Image.open(diagnostic / "first/opening.jpg").convert("RGB")
    cases = []
    for factor, dx, dy in [(1,0,0),(1,83,57),(.75,37,21),(1.25,59,33)]:
        def position(source):
            data = source.resize((round(source.width*factor), round(source.height*factor)), Image.Resampling.BILINEAR)
            canvas = Image.new("RGB", (data.width+dx, data.height+dy), (226,223,204))
            canvas.paste(data, (dx,dy))
            return canvas
        def gray(image):
            return np.asarray(image.convert("L"), dtype=np.int16)
        detected = opening_grid(gray(position(opening)))
        source_grid = opening_grid(gray(opening))
        # Score the footer separately from the existing opening grid finder.
        grid = Grid(tuple(round(x*factor)+dx for x in source_grid.xs),
                    tuple(round(y*factor)+dy for y in source_grid.ys))
        detected_size = (detected.width, len(detected.ys)-1) if detected else None
        for source, expected in zip(controls, (False,True,False), strict=True):
            image = position(source)
            result = flag_button(image, gray(image), grid)
            assert result is not None and result[0] == expected, (factor, result)
            assert abs(result[1] - (dx+248*factor)) <= 3 and abs(result[2] - (dy+649*factor)) <= 3
        erased = controls[0].copy()
        erased.paste((226,223,204), (200,630,300,670))
        image = position(erased)
        assert flag_button(image, gray(image), grid) is None
        duplicate = controls[0].copy()
        duplicate.paste(duplicate.crop((200,630,300,670)), (450,630))
        image = position(duplicate)
        assert flag_button(image, gray(image), grid) is None
        cases.append(dict(scale=factor, offset=[dx,dy], detected_opening=detected_size, footer_checks=5))
    return cases


if __name__ == "__main__":
    print("Checked raised, pressed, reset, absent and duplicate controls at", check())
