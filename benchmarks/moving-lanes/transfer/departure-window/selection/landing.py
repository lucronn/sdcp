"""Compare the first different January hop using the two original game cameras."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TRANSFER = HERE.parents[1]
sys.path[:0] = [str(TRANSFER / "decision-clock"), str(TRANSFER / "bay-footprint")]
from film import PAPER, text
from landings import landings, records


def read(path):
    return json.loads(path.read_bytes())


def measure(previous, selected):
    study = read(HERE.parent / "results.json")["courses"]["january"]
    frame = study["comparison"]["inputs"]["first_changed"]
    sides = {}
    for role, game in (("release", previous), ("trial", selected)):
        assert read(game / "practice.json")["notebook_sha256"] == study[role]["notebook"]
        frames, moves, _ = records(game)
        move, _ = moves[frame]
        jump = next(t for t in sorted(moves) if t >= frame and moves[t][1].get("key") == "ArrowUp")
        landing, = (item for item in landings(game) if item["decision_frame"] == jump)
        sides[role] = dict(first_input=move, common_picture=frames[frame], **landing)
    assert sides["release"]["common_picture"] == sides["trial"]["common_picture"]
    assert sides["release"]["bay_edges"] == sides["trial"]["bay_edges"]
    return dict(first_different_frame=frame, sides=sides)


def draw_comparison(result, games, output):
    before, after = result["sides"].values()
    wait = after["seconds"] - before["seconds"]
    canvas = Image.new("RGB", (1184, 560), PAPER)
    draw = ImageDraw.Draw(canvas)
    text(draw, 40, 29, f"What changed in {wait:.2f} seconds?", 43, bold=True)
    text(draw, 42, 94, "January practice course  /  Same opening, seen just before each landing", 23)
    for role, x, label in (("release", 42, "Old player"), ("trial", 620, "Revised player")):
        shot = result["sides"][role]
        data = (games[role] / "pictures" / (shot["airborne_jpeg"] + ".jpg")).read_bytes()
        assert sha256(data).hexdigest() == shot["airborne_jpeg"]
        left, right = shot["bay_edges"]
        center = (left + right) // 2
        bounds = (center - 87, 3, center + 87, 92)
        with Image.open(BytesIO(data)) as image:
            crop = image.convert("RGB").crop(bounds).resize((522, 267), Image.Resampling.NEAREST)
        text(draw, x, 149, f"{label}  /  Jump at {shot['seconds']:.1f} s", 26, bold=True)
        canvas.paste(crop, (x, 199))
        margin = shot["margin_px"]
        description = f"{-margin} px outside" if margin < 0 else f"{margin} px inside"
        occupied = "Frog home" if shot["landed_in_bay"] else "Empty bay"
        text(draw, x, 491, f"{description}   ·   {occupied}", 28, bold=True)
    canvas.save(output)


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("previous", type=Path)
    parser.add_argument("selected", type=Path)
    parser.add_argument("--image", type=Path)
    args = parser.parse_args()
    result = measure(args.previous, args.selected)
    print(json.dumps(result, indent=2))
    if args.image:
        draw_comparison(result, {"release": args.previous, "trial": args.selected}, args.image)
