"""Show the beginning, outward strafe and settled return on original game pixels."""

from PIL import Image, ImageDraw, ImageFont
from verify import HERE, record, excursion


def font(size, bold=False):
    for family in (
        ("Arial Bold.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("Arial.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(family, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render():
    page = Image.new("RGB", (1040, 675), "#f6f5ef")
    labels = ImageDraw.Draw(page)
    ink = "#182e35"
    labels.text((23, 13), "Finding the same crate again", font=font(32, True), fill=ink)
    labels.text(
        (24, 58),
        "Original game crops. The turquoise tick follows a patch on the crate.",
        font=font(19),
        fill="#42606a",
    )
    for column, label in enumerate(
        ("Starting view", "After the first strafe", "After correction")
    ):
        labels.text((24 + column * 338, 103), label, font=font(20, True), fill=ink)
    for row, direction in enumerate(("left", "right")):
        points = excursion(direction)["positions"]
        samples = record("settled-" + direction)["rows"]
        top = 143 + row * 261
        for column, k in enumerate((0, 2, len(samples) - 1)):
            x = 24 + column * 338
            with Image.open(HERE / samples[k]["file"]) as im:
                scene = im.resize((314, 214), Image.Resampling.NEAREST).convert("RGB")
            at = round(points[k] * 314 / 250)
            d = ImageDraw.Draw(scene)
            d.line((at, 87, at, 128), fill="#14323b", width=5)
            d.line((at, 87, at, 128), fill="#6bffe1", width=2)
            page.paste(scene, (x, top))
            labels.text(
                (x, top + 219),
                f"{direction.capitalize()} trial · {points[k]} px",
                font=font(19),
                fill=ink,
            )
    page.save(HERE / "crate-return.png", optimize=True)


if __name__ == "__main__":
    render()
