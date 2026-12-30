"""Render three crops from the checked COUNT archive."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import tarfile

from PIL import Image, ImageDraw, ImageFont


ARCHIVE = "50ebff1987d8359ad93d20a21145b7e03d5addce4d690bf12cf32bcb99d77186"


def draw_comparison(bench, source, output):
    assert sha256(source.read_bytes()).hexdigest() == ARCHIVE
    with tarfile.open(source, "r:xz") as archive:
        def picture(role, frame):
            ledger = json.load(archive.extractfile(role + "/pictures.json"))
            key, = [entry["image"] for entry in ledger if entry["frame"] == frame]
            data = archive.extractfile("pictures/" + key + ".jpg").read()
            assert sha256(data).hexdigest() == key
            return Image.open(BytesIO(data)).convert("RGB").crop((130, 10, 510, 390))

        opening = picture("parent", 92)
        assert opening.tobytes() == picture("candidate", 92).tobytes()
        images = [opening, picture("parent", 188), picture("candidate", 188)]

    canvas = Image.new("RGB", (1320, 756), "#101923")
    pen = ImageDraw.Draw(canvas)
    fonts = bench.parent / "site/fonts"
    white, quiet, mint = "#f2f6fa", "#bdcbd8", "#72e4c1"

    def write(x, y, value, size, color=white, bold=False):
        font = ImageFont.truetype(str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
        pen.text((x, y), value, font=font, fill=color, anchor="lt")

    write(50, 41, "Eight missed turns. One diamond.", 54, bold=True)
    write(51, 118, "I delayed one reply per player by 1.65 seconds. The counter kept running.", 30, quiet)
    columns = [
        ("Both players", "4.60 s", "The counter reads 1.", "One diamond. Two triangles.", "#b0cdfd"),
        ("Revision 42", "9.40 s", "Skipped the turn.", "0 points", "#ffa998"),
        ("Revision 43", "9.40 s", "Tapped Space at 4.80 s.", "1 point", mint),
    ]
    for index, (heading, clock, action, result, color) in enumerate(columns):
        x = 50 + 420 * index
        write(x, 196, heading, 27, color, True)
        write(x + 295, 199, clock, 24, quiet)
        canvas.paste(images[index], (x, 241))
        write(x, 654, action, 28, white, True)
        write(x, 697, result, 25, color)
    canvas.save(output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("benchmarks", type=Path)
    parser.add_argument("archive", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    draw_comparison(args.benchmarks.resolve(), args.archive, args.output)
