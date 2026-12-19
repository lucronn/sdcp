"""Replay the first different move on the wide board and the four minutes that followed it."""

from bisect import bisect_right
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from replay import encode, panel


def render():
    results = json.loads((HERE / "games.json").read_bytes())["wide"]
    change = json.loads((HERE / "changes.json").read_bytes())["wide"]
    cue = change["first_move_difference"]
    assert change["same_picture_for_first_change"]
    panels = [panel(role, results, HERE) for role in ("control", "trial")]
    labels = ("Takes the food route", "Checks the space first")
    font = ImageFont.load_default(size=18)
    title = ImageFont.load_default(size=22)

    def picture(tick, label):
        frame = Image.new("RGB", (840, 524), "#182027")
        pen = ImageDraw.Draw(frame)
        pen.text((12, 10), label, font=title, fill="white")
        pen.text(
            (733, 12),
            f"{tick // 1200}:{tick / 20 % 60:05.2f}",
            font=font,
            fill="#efdbb8",
        )
        for x, name, (timeline, pickups, photo) in zip(
            (12, 426), labels, panels, strict=True
        ):
            pen.text((x, 48), name, font=font, fill="white")
            if tick in timeline:
                scene, n = photo(timeline[tick])
                frame.paste(scene, (x, 75))
                pen.text(
                    (x, 490),
                    f"Food  {bisect_right(pickups, tick)}     Visible length  {n}",
                    font=font,
                    fill="white",
                )
            else:
                pen.text((x, 160), "No delivered picture", font=font, fill="white")
        return frame

    end = min(max(t) for t, _, _ in panels)
    encode(
        HERE / "first-choice.mp4",
        (
            picture(t, "Two choices at the same opening  /  real time")
            for t in range(max(1, cue - 80), min(end, cue + 200) + 1)
        ),
    )
    encode(
        HERE / "four-minutes.mp4",
        (
            picture(t, "Four minutes on the wide board  /  4× replay")
            for t in range(1, end + 1, 4)
        ),
    )


if __name__ == "__main__":
    render()
