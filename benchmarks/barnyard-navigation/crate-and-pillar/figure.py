"""Build the replay from the two measured strafes, holding each sampled view until the next."""

from io import BytesIO
from pathlib import Path
import tarfile

from PIL import Image, ImageDraw, ImageFont
from check import HERE, check, original


def font(size, bold=False):
    for name in (("DejaVuSans-Bold.ttf", "Arial Bold.ttf") if bold else ("DejaVuSans.ttf", "Arial.ttf")):
        for path in (name, str(Path("/System/Library/Fonts/Supplemental") / name)):
            try:
                return ImageFont.truetype(path, size)
            except OSError:
                continue
    return ImageFont.load_default(size=size)


def build():
    results = check()
    panels, delays = [], []
    with tarfile.open(HERE / "originals.tar.gz", "r:gz") as archive:
        for side in ("right", "left"):
            rows = results[side]["frames"]
            stages = ["Starting view", "Keys released", f"Stepped {side}", "Correction", "Settled"]
            for i, row in enumerate(rows):
                frame = Image.new("RGB", (560, 488), "#152129")
                draw = ImageDraw.Draw(frame)
                draw.text((30, 18), f"Strafe {side} and come back", font=font(26, True), fill="#f7f4e9")
                draw.text((30, 58), f"Barnyard Brimstone   /   {row['seconds']:.2f} s   /   {stages[i]}",
                          font=font(16), fill="#bdcfcb")
                with Image.open(BytesIO(original(archive, f"crate-{side}-{i}.png"))) as source:
                    frame.paste(source.convert("RGB").resize((500, 320), Image.Resampling.NEAREST), (30, 93))
                for key, y, color in (("pillar_x", 52, "#7ce1df"), ("crate_x", 145, "#ffca69")):
                    x0 = 30 + 2 * rows[0][key]
                    x = 30 + 2 * row[key]
                    y = 93 + 2 * y
                    draw.line((x0, y - 13, x0, y - 5), fill="#ffffff", width=2)
                    draw.line((x, y + 4, x, y + 13), fill=color, width=3)
                for x, key, label, color in ((30, "crate_x", "Crate edge", "#ffca69"),
                                              (298, "pillar_x", "Far pillar", "#7ce1df")):
                    delta = row[key] - rows[0][key]
                    draw.text((x, 434), f"{label}   {delta:+d} px", font=font(19, True), fill=color)
                panels.append(frame)
                delays.append(max(40, round(1000 * (rows[i + 1]["seconds"] - row["seconds"])))
                              if i + 1 < len(rows) else 1100)
    panels[0].save(HERE / "strafe.gif", save_all=True, append_images=panels[1:], duration=delays,
                   loop=0, disposal=2, optimize=False)


if __name__ == "__main__":
    build()
