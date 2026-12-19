"""Draw both measured paths on the original game image at the first different arrow."""

from pathlib import Path
import json
import sys

from PIL import Image, ImageDraw
from short_figure import font

HERE = Path(__file__).resolve().parent


def draw(route, photos, target, month="April"):
    case = route["crossings"][0]
    control, trial = case["selected"], case["trial"]
    assert control["start"]["picture"] == trial["start"]["picture"]
    cells = control["cells"] + trial["cells"]
    xs, ys = [n % 30 for n in cells], [n // 30 for n in cells]
    x0 = max(0, min(30 - 8, (min(xs) + max(xs)) // 2 - 3))
    y0 = max(0, min(20 - 5, (min(ys) + max(ys)) // 2 - 2))
    canvas = Image.new("RGB", (940, 470), "#17242c")
    pen = ImageDraw.Draw(canvas)
    pen.text(
        (24, 15),
        "Two ways to spend the same battery",
        font=font(34, True),
        fill="#f3f0e7",
    )
    pen.text(
        (26, 63),
        f"{month} maze   /   Both players start on this picture with {trial['start']['hud']['battery']} charge",
        font=font(20),
        fill="#c8d1cc",
    )
    with Image.open(photos / (trial["start"]["picture"] + ".jpg")) as source:
        width, height = source.size
        size = min(width / 30, height / 22)
        left = (width - 30 * size) / 2 + x0 * size
        top = (height - 20 * size) / 2 + y0 * size
        crop = source.convert("RGB").resize(
            (432, 270),
            Image.Resampling.NEAREST,
            box=(left, top, left + 8 * size, top + 5 * size),
        )
    for i, (title, outcome, color) in enumerate(
        (("Selected player", control, "#ffcf76"), ("Battery trial", trial, "#8bddd0"))
    ):
        x, y = 26 + i * 455, 139
        pen.text((x, 101), title, font=font(23, True), fill=color)
        canvas.paste(crop, (x, y))
        points = [
            (
                round(x + (cell % 30 - x0 + 0.5) * 54),
                round(y + (cell // 30 - y0 + 0.5) * 54),
            )
            for cell in outcome["cells"]
        ]
        for a, b in zip(points, points[1:]):
            pen.line([a, b], fill="#1a252a", width=5)
            pen.line([a, b], fill=color, width=2)
            mx, my = (a[0] + b[0]) / 2, (a[1] + b[1]) / 2
            dx, dy = (b[0] - a[0]) / 54, (b[1] - a[1]) / 54
            pen.polygon(
                [
                    (mx + 6 * dx, my + 6 * dy),
                    (mx - 5 * dx - 4 * dy, my - 5 * dy + 4 * dx),
                    (mx - 5 * dx + 4 * dy, my - 5 * dy - 4 * dx),
                ],
                fill=color,
            )
        pen.text(
            (x, 425),
            f"{len(outcome['arrows'])} {'move' if len(outcome['arrows']) == 1 else 'moves'}    {outcome['elapsed_game_s']:.1f} s    {outcome['arrival']['hud']['battery']} charge left",
            font=font(22, True),
            fill=color,
        )
    canvas.save(target)


if __name__ == "__main__":
    name = sys.argv[1] if len(sys.argv) == 2 else "april"
    if name not in ("april", "september", "july"):
        raise ValueError(name)
    if name == "september":
        case = json.loads((HERE / "september-exit.json").read_bytes())
        route = {"crossings": [case]}
    else:
        route = json.loads((HERE / (name + "-course.json")).read_bytes())["route"]
    draw(route, HERE / name / "pictures", HERE / (name + "-shortcut.png"), name.title())
