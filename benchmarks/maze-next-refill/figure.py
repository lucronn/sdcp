"""Show the same floor-nine entry and the later battery from ordinary practice pictures."""

from hashlib import sha256
import json
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render():
    selected = json.loads((HERE / "july-selected.json").read_bytes())["traces"][1]
    trial = json.loads((HERE / "july-live.json").read_bytes())["traces"][1]
    assert selected["registered_frame"] == trial["registered_frame"] == 11176
    assert trial["passed"] and not selected["passed"]
    control_dir = HERE.parent / "maze-flower-response/july-control/pictures"
    trial_dir = HERE / "july/pictures"
    panels = (
        ("Selected player", "Entered floor 9", control_dir, selected["entries"][0]),
        ("Trial player", "Entered floor 9", trial_dir, trial["entries"][0]),
        ("Three moves later", "Picked up the battery", trial_dir, trial["refill"]),
    )
    canvas = Image.new("RGB", (866, 372), "#192027")
    draw = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=25)
    detail = ImageFont.load_default(size=18)
    draw.text(
        (17, 13), "The same battery was three moves away", font=title, fill="white"
    )
    for i, (name, description, folder, source) in enumerate(panels):
        path = folder / (source["picture"] + ".jpg")
        assert sha256(path.read_bytes()).hexdigest() == source["picture"]
        with Image.open(path) as image:
            w, h = image.size
            tile = min(h / 22, w / 30)
            left, top = (w - 30 * tile) / 2, (h - 20 * tile) / 2
            bounds = (left + 2 * tile, top + tile, left + 12 * tile, top + 9 * tile)
            board = image.convert("RGB").resize(
                (270, 216), Image.Resampling.LANCZOS, box=bounds
            )
        x = 17 + i * 285
        draw.text((x, 55), name, font=detail, fill="#b5ddd8")
        canvas.paste(board, (x, 85))
        charge = source["hud"]["battery"]
        draw.text((x, 308), f"{description}", font=detail, fill="white")
        draw.text((x, 339), f"Charge   {charge}", font=detail, fill="#ffc165")
    canvas.save(HERE / "july-refill.png")


if __name__ == "__main__":
    render()
