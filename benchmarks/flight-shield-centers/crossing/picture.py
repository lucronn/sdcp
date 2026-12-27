"""Verify the original I camera and show the two warnings before the first loss."""
from io import BytesIO
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "tracking"))
from games import recording
from verify_pairs import unpack

FONTS = HERE.parents[2] / "site/fonts"
INK, PAPER, MUTED = "#101b25", "#f6f4ed", "#bacbd2"
MINT, GOLD = "#78f7c7", "#ffb66b"


def label(draw, x, y, words, size, color=PAPER, bold=False):
    face = ImageFont.truetype(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf"), size)
    draw.text((x, y), words, fill=color, font=face, anchor="lm")


def draw_crossing(cache=None):
    with recording("i", cache) as archive:
        data, photos = unpack(archive, "i")["trial"]
    turns = {r["frame"]: r for r in map(json.loads, data["turns.jsonl"].splitlines())}
    study = json.loads((HERE / "i-trial.json").read_bytes())
    warnings = study["warnings"]["moving"][:2]
    assert study["methods"]["moving"]["by_loss"]["276"] == [264, 268]
    assert [r["frame"] for r in warnings] == [264, 268]
    assert [turns[f]["ships"] for f in (264, 268, 276, 280)] == [8, 8, 7, 7]
    page = Image.new("RGB", (1440, 848), INK)
    d = ImageDraw.Draw(page)
    label(d, 46, 47, "SDCP     /     ASTEROID CAPITALIST     /     COURSE I", 23, MINT, True)
    label(d, 44, 114, "The red ship crossed my path.", 55, PAPER, True)
    label(d, 46, 177, "I held Down. In the replay, the detector flagged a crossing twice before the loss.", 29, MUTED)
    for i, frame in enumerate((264, 268, 276)):
        left = 46+i*454
        top = 281
        label(d, left, 242, f"{frame/20:.1f} s", 30, PAPER, True)
        label(d, left+305, 242, f"{turns[frame]['ships']} ships", 26, MINT if i < 2 else GOLD, True)
        with Image.open(BytesIO(photos[turns[frame]["image_sha256"]])) as game:
            page.paste(game.crop((62, 334, 430, 677)).resize((440, 410), Image.Resampling.LANCZOS), (left, top))
            page.paste(game.crop((0, 0, 553, 50)).resize((440, 40), Image.Resampling.LANCZOS), (left, top+410))
        if i < 2:
            w = warnings[i]
            assert w["original"] == turns[frame]["params"]["steps"][0]["keys"] == ["s"]
            label(d, left, 784, f"Predicted gap   {w['alternative']['gap']*8:.0f} px", 28, GOLD, True)
        else:
            label(d, left, 784, "First recorded loss", 28, GOLD, True)
    page.save(HERE / "crossing.png")


if __name__ == "__main__":
    draw_crossing(Path(sys.argv[1]) if len(sys.argv)>1 else None)
