"""Draw the same four forecasts and outcomes every time from the stored pair maps."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont


INK = "#0B1820"
WHITE = "#FAF8F0"
SKY = "#8FCBF8"
MINT = "#72F6C9"
CORAL = "#FFAC77"
SOFT = "#BDCED1"
RULE = "#34525F"
WIDTH, HEIGHT = 1600, 1032


def colors(changes):
    """Use one scale throughout, brightening faint changes by a square root."""
    stops = np.array([[5, 15, 23], [18, 69, 89], [27, 156, 166], [110, 234, 200], [255, 246, 178]])
    scale = np.linspace(0, 1, len(stops))
    data = [np.interp(np.sqrt(changes), scale, channel) for channel in stops.T]
    return Image.fromarray(np.stack(data, axis=-1).astype(np.uint8))


def draw(folder, fonts, output):
    data = json.loads((folder / "results.json").read_bytes())
    source = folder / "pairs.npz"
    assert sha256(source.read_bytes()).hexdigest() == data["predictions"]
    canvas = Image.new("RGB", (WIDTH, HEIGHT), INK)
    pen = ImageDraw.Draw(canvas)
    files = dict(bold="dm-sans-bold.ttf", regular="dm-sans.ttf", label="barlow-semibold.ttf")

    def write(x, y, text, size, width, color=WHITE, style="bold", anchor="lm"):
        font = ImageFont.truetype(str(fonts / files[style]), size)
        bounds = pen.textbbox((x, y), text, font=font, anchor=anchor)
        assert 0 <= bounds[0] < bounds[2] <= WIDTH and bounds[2]-bounds[0] <= width, text
        assert 0 <= bounds[1] < bounds[3] <= HEIGHT
        pen.text((x, y), text, font=font, anchor=anchor, fill=color)

    def center(x, y, text, size, width, color=WHITE):
        write(x, y, text, size, width, color, anchor="mm")

    lefts = [50, 370, 664, 984, 1278]
    write(49, 65, "What changes if I tap Space?", 58, 1130)
    write(1550, 65, "SDCP    /    200 MS FORECAST", 26, 370, SKY, "label", "rm")
    write(50, 133, "I gave the same model the same four pictures twice. I changed only the next move.",
          32, 1510, SOFT, "regular")
    pen.line((50, 182, 1550, 182), fill=RULE, width=2)
    for x, caption, color in [(186, "At 0.60 s", WHITE), (653, "Tap Space for 0.10 s", MINT),
                              (1267, "Wait", CORAL)]:
        center(x, 225, caption, 33, 540, color)
    for x, text in zip(lefts, ("Last picture", "Predicted", "Observed", "Predicted", "Observed"), strict=True):
        center(x+136, 282, text, 26, 277, SOFT)
    with np.load(source, allow_pickle=False) as archive:
        for i, name in enumerate(("gpress", "twhols")):
            row, = [r for r in data["games"][name]["pairs"] if r["frame"] == 12]
            assert row["ms"] == [100, 0] and row["outcome"] == ("correct", "reversed")[i]
            maps = archive[row["key"]]
            top = 320 + 306*i
            for x, idx in zip(lefts, [0, 2, 4, 3, 5], strict=True):
                raw = maps[idx]
                tile = Image.fromarray(np.rint(raw*255).astype(np.uint8)) if idx == 0 else colors(raw)
                pen.rectangle((x-1, top-1, x+272, top+170), outline=RULE, width=1)
                canvas.paste(tile.resize((272, 170), Image.Resampling.NEAREST), (x, top))
            write(50, top+50+170, name.upper(), 31, 270, SKY, "label")
            match = ("Right match. The bottom bar changed after the tap.",
                     "Wrong match. The two predictions were nearly interchangeable.")[i]
            write(369, top+50+170, match, 31, 1195)
    pen.line((50, 911, 1550, 911), fill=RULE, width=2)
    ramp = np.linspace(0, 1, 178)[None]
    canvas.paste(colors(ramp).resize((178, 24)), (50, 958))
    write(252, 970, "Brighter squares mean a bigger change.", 27, 629, SOFT, "regular")
    write(1550, 970, "Observed from 0.80 to 1.00 seconds", 27, 610, SOFT, "regular", "rm")
    canvas.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("study", type=Path)
    cli.add_argument("fonts", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    draw(args.study, args.fonts, args.output)
