"""Annotate the matched final cameras of the narrow run and the wider input replay."""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps

from audit import HERE, read
from film import FONTS, photo


def draw_ending(narrow, wide, diagnostic, output):
    recorded = read(HERE / "narrow-trial.json")
    measured = read(diagnostic)
    if not measured["all_positions_agree"]:
        raise ValueError("Cannot illustrate different move histories as the same position")
    original = photo(narrow, recorded["last_image"]).copy()
    full = photo(wide, measured["full_last_image"]).copy()
    draw = ImageDraw.Draw(full)
    x, y, pitch = read(HERE / "judge-grids.json")["wide"]
    for cell in measured["black_legal_at_stop"]:
        col, row = ord(cell[0]) - ord("a"), int(cell[1]) - 1
        cx, cy = x + (col + 0.5) * pitch, y + (row + 0.5) * pitch
        radius = 0.28 * pitch
        draw.ellipse(
            (cx - radius, cy - radius, cx + radius, cy + radius), outline="#ffd25c", width=8
        )
    out = Image.new("RGB", (1200, 750), "#f5f4ea")
    d = ImageDraw.Draw(out)
    head = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 39)
    lab = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 25)
    body = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 21)
    d.text((30, 20), "Where could black play next?", font=head, fill="#142d25")
    d.text(
        (30, 77),
        f"The wider run repeated all {measured['scripted_clicks']} clicks. All {measured['source_states']} distinct visible positions matched.",
        font=body,
        fill="#364e43",
    )
    for i, (pic, title, footer) in enumerate(
        (
            (original, "Narrow camera", "No complete capture line in view."),
            (
                full,
                "Wider camera",
                f"Gold rings mark all {len(measured['black_legal_at_stop'])} legal black targets.",
            ),
        )
    ):
        left = 30 + 590 * i
        d.text((left, 119), title, font=lab, fill="#142d25")
        d.rectangle((left, 163, left + 550, 668), fill="#293a33")
        pic = ImageOps.contain(pic, (550, 505), Image.Resampling.LANCZOS)
        out.paste(pic, (left + (550 - pic.width) // 2, 163 + (505 - pic.height) // 2))
        d.text((left, 688), footer, font=body, fill="#142d25")
    out.save(output, quality=89, optimize=True)


if __name__ == "__main__":
    draw_ending(*map(Path, sys.argv[1:5]))
