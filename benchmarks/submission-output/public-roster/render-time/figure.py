"""Draw the two paired maze times from the retained Linux runs."""

from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont, ImageOps

from compare import compare, contents

HERE = Path(__file__).resolve().parent


def figure():
    result = compare()
    runs = result["runs"]
    canvas = Image.new("RGB", (1040, 600), "#faf8f2")
    draw = ImageDraw.Draw(canvas)

    def label(x, y, text, size, fill="#182d34"):
        draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=fill)

    label(26, 20, "Thirty seconds in the same maze", 37)
    label(27, 76, "Elapsed seconds on the VPS. Same notebook and four virtual CPUs per run.", 19)
    xs, length = 218, 405
    top = max(r["episode_wall_s"] for r in runs.values()) * 1.14
    for i, (name, display, color) in enumerate([
        ("desktop-1", "Desktop guest", "#845826"), ("worker-1", "Separate worker", "#226e6c"),
        ("desktop-2", "Desktop guest", "#845826"), ("worker-2", "Separate worker", "#226e6c"),
    ]):
        y = 159 + (i // 2) * 158 + (i % 2) * 51
        if i % 2 == 0:
            label(27, y-35, f"Pair {i // 2 + 1}", 18)
        label(27, y+3, display, 20)
        wall = runs[name]["episode_wall_s"]
        width = round(length * wall / top)
        draw.rectangle((xs, y+2, xs+width, y+27), fill=color)
        label(xs+width+8, y+3, f"{wall:.1f} s", 18)
    jpg = contents(HERE / "worker-1.tar.xz")["best.jpg"]
    with Image.open(BytesIO(jpg)) as source:
        panel = ImageOps.contain(source.convert("RGB"), (375, 275))
    canvas.paste(panel, (640, 143))
    label(640, 153+panel.height, f"First worker run · {runs['worker-1']['score']} maze points", 17)
    label(27, 489, "Time waiting for frame pictures", 21)
    for i in (1, 2):
        shared, own = (runs[f"{host}-{i}"]["wait_for_picture_s"] for host in ("desktop", "worker"))
        label(27, 532+(i-1)*28, f"Pair {i}     {shared:.1f} s on the desktop guest     ·     {own:.1f} s on the separate worker", 18)
    canvas.save(HERE / "maze-times.jpg", quality=92)


if __name__ == "__main__":
    figure()
