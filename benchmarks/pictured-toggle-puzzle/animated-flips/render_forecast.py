"""Show the most tiles changed by a verified forecast on one real board."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

from check_outcomes import board_state, check_predictions


def render(folder, destination):
    columns = json.loads((folder / "viewport.json").read_bytes())["columns"]
    moves = check_predictions(folder, columns)["moves"]
    eligible = [m for m in moves if m["exact"] and m["confirmation_picture"]]
    move = max(eligible, key=lambda m: (m["changed_tiles"], m["frame"]))
    with tarfile.open(folder / "take1.tar.gz") as tape:
        def picture(digest):
            data = tape.extractfile(f"take1/pictures/{digest}.jpg").read()
            assert sha256(data).hexdigest() == digest
            return Image.open(BytesIO(data)).convert("RGB")

        before = picture(move["before_picture"])
        after = picture(move["confirmation_picture"])

    expected = move["expected"]
    assert board_state(after, columns) == expected
    assert (board_state(before, columns) ^ expected).bit_count() == move["changed_tiles"]
    # Both source images are original 248-pixel observations. The middle panel
    # reconstructs only the predicted light/dark fills recorded before input.
    board_size = columns * 48
    edge = (before.width - board_size) // 2
    crop = (edge, edge, edge + board_size, edge + board_size)
    prediction = Image.new("RGB", (board_size, board_size), "#31353a")
    grid = ImageDraw.Draw(prediction)
    for cell in range(columns**2):
        y, x = divmod(cell, columns)
        x, y = x * 48, y * 48
        fill = "white" if expected & (1 << cell) else "#545454"
        grid.rectangle((x+1, y+1, x+46, y+46), fill=fill)

    page = Image.new("RGB", (1008, 468), "#f3f2ed")
    ink = "#1c2423"
    draw = ImageDraw.Draw(page)
    title = ImageFont.load_default(size=32)
    label = ImageFont.load_default(size=20)
    body = ImageFont.load_default(size=16)
    draw.text((32, 18), f"One click, {columns**2} tile predictions", font=title, fill=ink)
    draw.text((32, 64), "SDCP learned this move by watching an earlier click on the same tile.",
              font=body, fill=ink)
    panels = (
        ("Before the click", before.crop(crop)),
        ("Predicted before input", prediction),
        ("Observed after the click", after.crop(crop)),
    )
    for index, (caption, photo) in enumerate(panels):
        x = 32 + index * 328
        draw.text((x, 107), caption, font=label, fill=ink)
        page.paste(photo.resize((264, 264), Image.Resampling.NEAREST), (x, 143))
    lead = move["ahead_of_two_confirming_pictures_ms"] / 1000
    details = (f'{move["changed_tiles"]} tiles changed. All {columns**2} matched. '
               f'Two later screen readings confirmed the board {lead:.2f} seconds after the prediction.')
    draw.text((32, 429), details, font=body, fill=ink)
    page.save(destination)
    return move


if __name__ == "__main__":
    print(json.dumps(render(*map(Path, sys.argv[1:])), indent=2))
