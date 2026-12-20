"""Draw one organizer frame and the collision pixels removed in that frame."""

import argparse
import json
from pathlib import Path
import sys
from PIL import Image, ImageChops, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "next-refill"))
from figure import font


def draw(root):
    ex = json.loads((HERE / "geometry.json").read_bytes())["example"]
    board = Image.open(root / "board.png").convert("RGB")
    lost = ImageChops.subtract(
        Image.open(root / "original-mask.png"), Image.open(root / "selected-mask.png")
    )
    canvas = Image.new("RGB", (928, 506), "#12232b")
    pen = ImageDraw.Draw(canvas)
    white, grey, blue, pink = "#f4f4e9", "#b6c7c7", "#35d2da", "#fb4b93"
    pen.text(
        (20, 14), "Which orange pixels can the car actually reach?", font=font(26, True), fill=white
    )
    pen.text(
        (20, 54),
        f"Off Line   /   {ex['frame'] / 20:g} seconds into the recorded race",
        font=font(17),
        fill=grey,
    )
    x, y = ex["player"]
    around = (x - 30, y - 27, x + 30, y + 33)
    annotated = board.copy()
    on = ImageDraw.Draw(annotated)
    on.rectangle(around, outline=pink, width=2)
    a, b, c, d = ex["positive_control_box"]
    on.rectangle((a - 2, b - 2, c + 1, d + 1), outline=blue, width=2)
    canvas.paste(annotated.resize((360, 360), Image.Resampling.NEAREST), (20, 112))
    pen.text((20, 85), "Original picture", font=font(18, True), fill=white)
    pen.text((402, 85), "Collision close-up", font=font(18, True), fill=white)
    zoom = board.crop(around)
    zoom.paste(pink, (0, 0, zoom.width, zoom.height), lost.crop(around))
    canvas.paste(zoom.resize((192, 192), Image.Resampling.NEAREST), (402, 112))
    pen.text((611, 125), "Removed near the car", font=font(18, True), fill=pink)
    pen.text((611, 159), f"{ex['pixels']} pixels", font=font(25, True), fill=white)
    pen.text((611, 202), "Reachable contacts changed", font=font(17), fill=grey)
    pen.text(
        (611, 232),
        f"{ex['contact_changes']} of {ex['reachable']:,}",
        font=font(27, True),
        fill=white,
    )
    pen.line((403, 331, 901, 331), fill="#3f555a", width=1)
    pen.text((402, 354), "Obstacle farther up the road", font=font(19, True), fill=blue)
    pen.text(
        (402, 391),
        f"Hiding it changes {ex['positive_control_contacts']} reachable contacts.",
        font=font(18),
        fill=white,
    )
    pen.text(
        (402, 424), "Right is requested 0.15 seconds earlier.", font=font(23, True), fill=white
    )
    canvas.save(HERE / "collision.png")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rendered_evidence", type=Path)
    draw(parser.parse_args().rendered_evidence)
