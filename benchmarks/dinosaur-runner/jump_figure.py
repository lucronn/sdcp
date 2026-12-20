"""Plot the pictured runner top and the two matched landing pictures from the Mac."""

from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

from landing_check import head
from read_game import HERE, Game


def render(output):
    games = [Game(HERE / ("mac-" + tag + ".tar.xz")) for tag in ("endurance", "repair")]
    colors = ["#315a78", "#c05c32"]
    image = Image.new("RGB", (1080, 520), "#f7f7ee")
    draw = ImageDraw.Draw(image)
    font_dir = HERE.parents[1] / "site/fonts"

    def label(x, y, text, size=20, color="#18362f", bold=False):
        name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
        draw.text(
            (x, y),
            text,
            fill=color,
            anchor="lt",
            font=ImageFont.truetype(str(font_dir / name), size),
        )

    label(38, 27, "The short jump landed two frames earlier", 38, bold=True)
    label(39, 86, "Same cactus group on Mac. One frame = 0.05 seconds.")
    x = lambda frame: 80 + (frame - 748) * 18
    y = lambda top: 147 + (top - 88) * 1.64
    for value, text in [(110, "High"), (211, "Ground")]:
        level = round(y(value))
        draw.line((78, level, 663, level), fill="#bdc9be", width=2)
        label(80, level + 6, text, 16)
    for frame in [748, 756, 764, 772, 780]:
        label(x(frame) - 12, 385, str(frame), 16)
    label(275, 427, "Organizer frame", 20)
    for index, (game, color) in enumerate(zip(games, colors)):
        points = [(x(f), y(head(game, f))) for f in range(748, 781)]
        draw.line(points, fill=color, width=4)
        f = (765, 763)[index]
        a, b = x(f), y(head(game, f))
        draw.ellipse((a - 5, b - 5, a + 5, b + 5), fill=color)
        row = 133 + 143 * index
        draw.line((707, row + 9, 737, row + 9), fill=color, width=5)
        title = ("Installed", "Short hold")[index]
        label(749, row, title, 22, color, True)
        part = game.picture(763).crop((0, 142, 180, 267))
        image.paste(part.resize((154, 107), Image.Resampling.LANCZOS), (707, row + 29))
        label(873, row + 53, "Frame 763", 17)
        label(873, row + 79, ("In the air", "On the ground")[index], 17, color)
    label(
        42,
        476,
        "Both requested the third jump at frame 780. Both showed GAME OVER at frame 782.",
        20,
    )
    image.save(output)


if __name__ == "__main__":
    render(Path(sys.argv[1]))
