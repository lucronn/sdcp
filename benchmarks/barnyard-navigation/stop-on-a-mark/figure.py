"""Render the recorded crop, marking the requested and measured crate positions."""

from io import BytesIO
import tarfile

from PIL import Image, ImageDraw, ImageFont
from check import HERE, check, original


def render():
    data = check()
    rows = data["frames"]
    base = rows[1]["crate_x"]
    panels, durations = [], []
    large = ImageFont.load_default(size=24)
    small = ImageFont.load_default(size=17)
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        for i, row in enumerate(rows):
            target = 24 if i <= 6 else 0
            scene = Image.new("RGB", (540, 436), "#192027")
            draw = ImageDraw.Draw(scene)
            draw.text((20, 10), "Stop at the mark. Then come back.", fill="white", font=large)
            if i == 0:
                action = "Checking the starting view"
            elif i == 1:
                action = "Starting mark"
            elif row["key"] is None:
                action = "Stop confirmed with keys released"
            else:
                action = {"KeyA": "Stepped left", "KeyD": "Stepped right"}[row["key"]]
            draw.text((20, 46), f"{max(0, row['seconds']):.2f} s   /   {action}", fill="#d9e0e3", font=small)
            with Image.open(BytesIO(original(archive, row["file"]))) as crop:
                scene.paste(crop.convert("RGB").resize((500, 320), Image.Resampling.NEAREST), (20, 73))
            for x, colour, y in ((base+target, "#80e7de", 365), (row["crate_x"], "#ffc165", 380)):
                pixel = 20+2*x
                draw.line((pixel, y, pixel, y+10), fill=colour, width=3)
            draw.text((20, 405), f"Goal  {target:+d} px", fill="#80e7de", font=small)
            draw.text((210, 405), f"Crate  {row['offset_px']:+d} px", fill="#ffc165", font=small)
            panels.append(scene)
            durations.append(round(1000*(rows[i+1]["seconds"]-row["seconds"])) if i+1 < len(rows) else 1400)
    panels[0].save(HERE / "replay.gif", save_all=True, append_images=panels[1:],
                   duration=durations, loop=0, disposal=2)


if __name__ == "__main__":
    render()
