"""Render the distinct Linux headings from original camera JPEGs for independent transcription."""

import argparse
import sys
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from score import header, read


def headings(root, case, box):
    crops = {}
    for role in ("release", "trial"):
        folder = root / f"{case}-{role}"
        packets = read(folder / "pictures.json")
        keys = dict.fromkeys(key for packet in packets for _, key in packet["recent"])
        for key in keys:
            data = folder / "pictures" / (key + ".jpg")
            assert sha256(data.read_bytes()).hexdigest() == key
            with Image.open(data) as image:
                crop = header(image.convert("RGB"), box)
                crops.setdefault(sha256(crop.tobytes()).hexdigest(), crop)
    return crops


def draw_sheet(root, output, labels=None):
    boxes = read(HERE.parent / "labels.json")
    columns = {
        case: headings(root, case, boxes[case]["box"]) for case in ("fresh", "transfer")
    }
    height = 100 + 55 * max(map(len, columns.values()))
    sheet = Image.new("RGB", (1100, height), "#f4f1ea")
    draw = ImageDraw.Draw(sheet)
    fonts = HERE.parents[3] / "site/fonts"
    title = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 25)
    text = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 16)
    draw.text((24, 13), "Ubuntu camera · level headings", font=title, fill="#192c32")
    for col, (case, crops) in enumerate(columns.items()):
        x = 24 + 540 * col
        draw.text(
            (x, 61),
            {"fresh": "Fresh sequence", "transfer": "Second author"}[case],
            font=text,
            fill="#47575a",
        )
        if labels is not None:
            assert crops.keys() == labels[case]["headings"].keys()
        for row, (key, crop) in enumerate(crops.items()):
            top = 93 + 55 * row
            draw.text((x, top + 3), key[:6], fill="#47575a", font=text)
            crop.thumbnail((456, 46), Image.Resampling.LANCZOS)
            sheet.paste(crop, (x + 67, top))
    sheet.save(output)
    return columns


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--check-labels", action="store_true")
    args = cli.parse_args()
    draw_sheet(
        args.records,
        args.output,
        read(HERE / "linux-headings.json") if args.check_labels else None,
    )
