"""Show the organizer's starting picture and enlarge the two printed phrases read by the trial."""

import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont


def draw(source, destination):
    with Image.open(source) as im:
        original = im.convert("RGB")
    assert original.size == (1600, 1000)
    page = Image.new("RGB", (1024, 860), "#f5f2eb")
    ink = "#202927"
    accent = "#ffc54e"
    paint = ImageDraw.Draw(page)
    regular = lambda n: ImageFont.load_default(size=n)
    paint.text(
        (40, 25),
        "What the agent reads before pressing Space",
        font=regular(36),
        fill=ink,
    )
    preview = original.resize((800, 500), Image.Resampling.LANCZOS)
    page.paste(preview, (112, 89))
    for box in [(76, 4, 344, 28), (984, 680, 1220, 696)]:
        x, y, r, b = box
        paint.rectangle(
            (112 + x // 2 - 2, 89 + y // 2 - 2, 112 + r // 2 + 2, 89 + b // 2 + 2),
            outline=accent,
            width=3,
        )
    for title, box, y in [
        ("Title credit", (76, 4, 344, 28), 617),
        ("Start instruction", (984, 680, 1220, 696), 736),
    ]:
        paint.text((112, y), title, font=regular(21), fill=ink)
        patch = original.crop(box)
        patch = patch.resize(
            (patch.width * 3, patch.height * 3), Image.Resampling.NEAREST
        )
        page.paste(patch, (112, y + 32))
    page.save(destination, optimize=True)


if __name__ == "__main__":
    draw(*map(Path, sys.argv[1:]))
