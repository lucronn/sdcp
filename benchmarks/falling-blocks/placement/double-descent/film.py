"""Render the same Mac seed at its first changed move and over the full three minutes."""

from bisect import bisect_right
from io import BytesIO
from itertools import repeat
import json
from pathlib import Path
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from check_games import contents, history

sys.path.insert(0, str(HERE.parents[2] / "growing-trail/long-games"))
from replay import encode


def render(result):
    comparison = result["forks"]["mac"]
    first = comparison["first_change"]
    assert first and comparison["prior_pictures_identical"]
    games = result["games"]["mac"]
    roles = ("previous", "candidate")
    records = {}
    for role, root in zip(roles, (HERE / "initial", HERE / "confirmed"), strict=True):
        files = contents(root / f"mac-{role}.tar.xz")
        count = sorted(c["frame"] for c in games[role]["clears"] for _ in c["rows"])
        records[role] = files, history(files), count
    headings = ("Single tap", "Release, then two taps")
    heading = ImageFont.load_default(size=25)
    label = ImageFont.load_default(size=19)
    small = ImageFont.load_default(size=16)
    size = (704, 790)

    def picture(tick, close):
        image = Image.new("RGB", size, "#192329")
        pen = ImageDraw.Draw(image)
        title = "The first changed move" if close else "Rows cleared in three minutes"
        pen.text((18, 10), title, font=heading, fill="white")
        pen.text((684, 16), f"{tick/20:.2f} s", anchor="ra", font=small, fill="white")
        for role, title, x in zip(roles, headings, (20, 363), strict=True):
            files, ticks, clears = records[role]
            pen.text((x, 50), title, font=label, fill="#e8efeb")
            with Image.open(
                BytesIO(files["pictures/" + ticks[tick] + ".jpg"])
            ) as board:
                image.paste(board.crop((262, 38, 586, 682)), (x, 84))
            if close:
                row = next(
                    (
                        r[role]["top"]
                        for r in comparison["pictures"]
                        if r["frame"] == tick
                    ),
                    None,
                )
                caption = (
                    f"Top of piece: row {row+1}"
                    if row is not None
                    else "Watching the piece"
                )
            else:
                n = bisect_right(clears, tick)
                caption = f"{n} row" + ("" if n == 1 else "s")
            pen.text((x, 737), caption, font=label, fill="#fcd280")
        pen.text(
            (20, 766),
            (
                "0.1× speed   ·   Each frame is 50 ms of game time"
                if close
                else "15× speed   ·   Rows counted from the original pictures"
            ),
            font=small,
            fill="#cfdddf",
        )
        return image

    def frames():
        for tick in range(first - 4, first + 9):
            yield from repeat(picture(tick, True), 10)
        for tick in range(1, 3597, 15):
            yield picture(tick, False)
        yield from repeat(picture(3596, False), 40)

    encode(HERE / "descent.mp4", frames(), size=size)


if __name__ == "__main__":
    render(json.loads((HERE / "confirmed.json").read_bytes()))
