"""Show both unaltered maze regions at 3.6 game seconds."""

from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
from callback_check import check


def render(folder):
    results = check()
    board = Image.new("RGB", (960, 470), "#f8f7f2")
    draw = ImageDraw.Draw(board)

    def label(x, y, text, size, color="#202529"):
        draw.text((x, y), text, font=ImageFont.load_default(size=size), fill=color)

    label(22, 14, "Both mazes at 3.6 seconds", 29)
    for x, name, heading, action in (
        (22, "selected", "Selected notebook", "Pressed Space on turn one"),
        (492, "one-error", "One test error", "Skipped turn one"),
    ):
        data = results[name]
        label(x, 63, heading, 25)
        label(x, 99, action, 18)
        with Image.open(folder / (name + "-3.6.jpg")) as image:
            scene = image.crop((320, 338, 765, 558))
            score = image.crop((410, 4, 624, 35))
            board.paste(scene, (x, 137))
            board.paste(score.resize((428, 62), Image.Resampling.NEAREST), (x, 364))
        label(x, 436, f"First point at {data['first_point_s']:.1f} seconds", 18)
    board.save(folder / "two-replies.png")


if __name__ == "__main__":
    render(Path(__file__).resolve().parent / "callback")
