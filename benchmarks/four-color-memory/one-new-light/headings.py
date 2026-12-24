"""Show every distinct score label used in the independent count, cut from the original cameras."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont
from score import HERE, header, read


def sheet(records, output):
    labels = read(HERE / "labels.json")
    canvas = Image.new("RGB", (1050, 610), "#f4f1ea")
    draw = ImageDraw.Draw(canvas)
    fonts = HERE.parents[2] / "site/fonts"
    bold = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 25)
    regular = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 19)
    draw.text(
        (24, 16),
        "The level headings in the original cameras",
        font=bold,
        fill="#192c32",
    )
    for col, (case, title) in enumerate(
        (
            ("development", "Development"),
            ("fresh", "Fresh"),
            ("transfer", "Second author"),
        )
    ):
        data = labels[case]
        found = {}
        for role in ("release", "final" if case == "development" else "trial"):
            folder = records / f"{case}-{role}"
            for packet in read(folder / "pictures.json"):
                for _, key in packet["recent"]:
                    if len(found) == len(data["headings"]):
                        break
                    with Image.open(folder / "pictures" / (key + ".jpg")) as image:
                        crop = header(image, data["box"])
                        digest = sha256(crop.tobytes()).hexdigest()
                        found.setdefault(digest, crop.copy())
        assert found.keys() == data["headings"].keys()
        x = 24 + 344 * col
        draw.text((x, 70), title, font=regular, fill="#47575a")
        for row, (key, crop) in enumerate(found.items()):
            crop.thumbnail((316, 40), Image.Resampling.LANCZOS)
            canvas.paste(crop, (x, 111 + 43 * row))
    canvas.save(output)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    sheet(args.records, args.output)
