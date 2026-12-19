"""Show the original decision picture next to the open regions measured on that picture."""

from io import BytesIO
import json
from PIL import Image, ImageDraw, ImageFont
from verify_openings import HERE, board, contents, empty_region, neighbor


def render():
    incident = json.loads((HERE / "first-pocket.json").read_bytes())
    files = contents(HERE.parent / "long-games" / "trial-wide.tar.xz")
    jpg = files["pictures/" + incident["picture"] + ".jpg"]
    cells, food = board(jpg, [800, 600])
    with Image.open(BytesIO(jpg)) as im:
        original = im.convert("RGB").crop((200, 100, 600, 500))
    annotated = original.copy()
    pen = ImageDraw.Draw(annotated)
    occupied = cells | {tuple(incident["committed"])}
    for direction, key, color in ((2, "Left", "#104154"), (0, "Right", "#70421d")):
        step = neighbor(incident["committed"], direction)
        seen = empty_region(step, occupied)
        assert len(seen) == incident["reachable_empty_cells"][key]
        for x, y in seen:
            if (x, y) != food:
                pen.rectangle((16 * x, 16 * y, 16 * x + 14, 16 * y + 14), fill=color)
    for key, color in (("head", "#ffe88f"), ("committed", "white")):
        x, y = incident[key]
        pen.rectangle(
            (16 * x, 16 * y, 16 * x + 15, 16 * y + 15), outline=color, width=2
        )
    canvas = Image.new("RGB", (842, 514), "#182027")
    pen = ImageDraw.Draw(canvas)
    label = ImageFont.load_default(size=18)
    title = ImageFont.load_default(size=24)
    pen.text(
        (14, 8),
        "The turn before a 44-square snake got trapped",
        font=title,
        fill="white",
    )
    pen.text((14, 48), "Game picture at 112.2 seconds", font=label, fill="#eddfc7")
    pen.text((430, 48), "Open squares before the turn", font=label, fill="#eddfc7")
    canvas.paste(original, (14, 77))
    canvas.paste(annotated, (428, 77))
    pen.text((14, 485), "Green body     Red food", font=label, fill="white")
    pen.text((428, 485), "Left  562", font=label, fill="#87cfed")
    pen.text((564, 485), "Right  18", font=label, fill="#efa85b")
    canvas.save(HERE / "openings.png")


if __name__ == "__main__":
    render()
