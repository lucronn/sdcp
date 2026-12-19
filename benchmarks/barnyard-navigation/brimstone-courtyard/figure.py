"""Draw the same piece of the crate at three points in the uncut public replay."""

from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
read = run_path(str(HERE.parent / "sideways-jump" / "spectator.py"))["read"]
frames, pictures = read(HERE / "spectator.tar.xz")
result = json.loads((HERE / "results.json").read_bytes())
sheet = Image.new("RGB", (840, 225), "#171718")
draw = ImageDraw.Draw(sheet)
font = ImageFont.load_default(size=18)
for i, (row, title) in enumerate(
    ((1, "Before stepping"), (2, "After stepping left"), (4, "After the correction"))
):
    frame = frames[result["spectator_frames_for_return"][row]]
    frame_image = Image.open(BytesIO(pictures[frame["picture"]]))
    tile = frame_image.crop((430, 345 - 80 + 89, 430 + 134, 345 - 80 + 159))
    x = 8 + 280 * i
    sheet.paste(tile.resize((268, 140), Image.Resampling.NEAREST), (x, 46))
    offset = result["spectator_edge_x"][row]
    at = x + 2 * offset
    draw.line((at, 159, at, 187), fill="#47ddff", width=2)
    draw.text((x, 12), title, fill="white", font=font)
    draw.text((x, 192), f"Crate edge at pixel {offset}", fill="white", font=font)
sheet.save(HERE / "crate.png")
