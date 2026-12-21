"""Verify the score and best digits in both original checkpoint pictures."""

from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image, ImageDraw, ImageOps

HERE = Path(__file__).resolve().parent
ARMS = ("comparison", "fresh")
CHECKPOINTS = ("six_minutes", "finish")


def read(path):
    return json.loads(path.read_bytes())


def panel_bounds(image):
    # Both tan score boxes have an unbroken horizontal line above the numbers.
    pixels = np.asarray(image.convert("RGB"))
    tan = np.max(abs(pixels[92].astype(int) - [187, 173, 160]), axis=1) < 12
    columns = np.flatnonzero(tan)
    spans = np.split(columns, np.flatnonzero(np.diff(columns) > 1) + 1)
    panels = [g for g in spans if len(g) >= 25 and g[0] > 350]
    if len(panels) != 2:
        raise ValueError("Both original score boxes must be visible")
    return [(int(group[0]) + 3, 114, int(group[-1]) - 2, 141) for group in panels]


def crop_for_reader(image, box):
    strip = ImageOps.autocontrast(image.crop(box).convert("L"))
    padded = ImageOps.expand(strip, border=(4, 6), fill=strip.getpixel((0, 0)))
    return padded.resize(
        (padded.width * 5, padded.height * 5), Image.Resampling.LANCZOS
    )


def review(ocr=False):
    recorded = None if ocr else read(HERE / "score-review.json")
    result = {}
    sheet = Image.new("RGB", (640, 250), "#ffffff")
    draw = ImageDraw.Draw(sheet)
    with TemporaryDirectory() as temporary:
        crops = {}
        for side, arm in enumerate(ARMS):
            folder = HERE / arm
            report = read(folder / "pictured.json")
            for j, checkpoint in enumerate(CHECKPOINTS):
                ref = report[checkpoint]
                source = folder / "evidence" / f"{ref['frame']}.jpg"
                original = sha256(source.read_bytes()).hexdigest()
                assert original == ref["image"]
                name = f"{arm}-{checkpoint}"
                row = dict(
                    image_sha256=original,
                    frame=ref["frame"],
                    first_read=ref["score"],
                    panels={},
                )
                with Image.open(source) as im:
                    assert im.size == (840, 850)
                    sheet.paste(
                        im.crop((380, 77, 692, 153)), (side * 320, j * 125 + 25)
                    )
                    draw.text(
                        (side * 320 + 7, j * 125 + 6),
                        arm + " / " + checkpoint.replace("_", " "),
                        fill="black",
                    )
                    for role, box in zip(
                        ("score", "best"), panel_bounds(im), strict=True
                    ):
                        strip = crop_for_reader(im, box)
                        path = Path(temporary) / f"{name}-{role}.png"
                        strip.save(path)
                        crops[path] = (name, role)
                        row["panels"][role] = dict(
                            box=list(box), pixels=sha256(strip.tobytes()).hexdigest()
                        )
                result[name] = row
        if ocr:
            value = subprocess.check_output(
                ["swift", HERE / "read_scores.swift", *crops], text=True
            )
            values = dict(line.split(" ", 1) for line in value.splitlines())
        for path, (name, role) in crops.items():
            number = (
                values[path.name] if ocr else recorded[name]["panels"][role]["text"]
            )
            assert number.isascii() and number.isdigit()
            result[name]["panels"][role]["text"] = number
        for name, row in result.items():
            panels = row["panels"]
            assert panels["score"]["text"] == panels["best"]["text"]
            row["score"] = int(panels["score"]["text"])
            assert row["first_read"] is None or row["first_read"] == row["score"]
    if ocr:
        (HERE / "score-review.json").write_text(json.dumps(result, indent=2) + "\n")
        sheet.save(HERE / "score-pictures.png")
    else:
        assert result == recorded
        with Image.open(HERE / "score-pictures.png") as saved:
            for x in (0, 320):
                for y in (25, 150):
                    region = (x, y, x + 312, y + 76)
                    assert (
                        sheet.crop(region).tobytes()
                        == saved.convert("RGB").crop(region).tobytes()
                    )
    return result


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument(
        "--read-with-vision",
        action="store_true",
        help="Read both counters with Apple Vision on macOS",
    )
    for name, row in review(cli.parse_args().read_with_vision).items():
        print(name, row["score"])
