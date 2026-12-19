"""Replay the first different move on the wide board and the four minutes that followed it."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from replay import encode, panel


def painter(panels):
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

    return picture


def render():
    results = json.loads((HERE / "games.json").read_bytes())["wide"]
    change = json.loads((HERE / "changes.json").read_bytes())["wide"]
    cue = change["first_move_difference"]
    assert change["same_picture_for_first_change"]
    panels = [panel(role, results, HERE) for role in ("control", "trial")]
    picture = painter(panels)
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


def render_long():
    from trajectory import plot_recordings

    settings = json.loads((HERE / "protocol.json").read_bytes())["settings"]
    previous = HERE.parent / "long-games"
    old = json.loads((previous / "paired.json").read_bytes())["wide"]["trial"]
    new = json.loads((HERE / "ten-minutes.json").read_bytes())["pairs"]["wide"]["trial"]
    results = {"control": old, "trial": new}
    archives = {
        "control": {k: previous / f"trial-{k}.tar.xz" for k in settings},
        "trial": {k: HERE / f"ten-{k}.tar.xz" for k in settings},
    }
    panels = [panel(role, results, archive=archives[role]["wide"]) for role in results]
    picture = painter(panels)
    end = min(max(t) for t, _, _ in panels)
    encode(
        HERE / "ten-minutes.mp4",
        (
            picture(t, "Ten minutes on the wide board  /  10x speed")
            for t in range(1, end + 1, 10)
        ),
    )
    plot_recordings(
        settings,
        archives,
        {"control": "Previous player", "trial": "Checks the space first"},
        HERE / "ten-minute-length.png",
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--ten-minutes", action="store_true")
    if p.parse_args().ten_minutes:
        render_long()
    else:
        render()
