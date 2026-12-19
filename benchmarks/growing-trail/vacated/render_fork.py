"""Show the actual square that cleared and replay both players through the following restart."""

import argparse
from io import BytesIO
import json
from PIL import Image, ImageDraw, ImageFont
from observed_openings import (
    HERE,
    KEYS,
    POCKETS,
    Pictures,
    contents,
    empty_region,
    neighbor,
)
from film import painter
from replay import encode, panel
from measure_trail import count


def setup():
    rules = json.loads((HERE / "protocol.json").read_bytes())
    viewport = rules["settings"]["fresh"]["viewport"]
    cue = next(
        row
        for row in json.loads((HERE / "openings.json").read_bytes())["fresh"]
        if row["options"]["intended"]["includes_vacated"]
    )
    return viewport, cue


def figure():
    size, cue = setup()
    source = contents(POCKETS / "ten-fresh.tar.xz")
    left, top = (size[0] - 400) // 2, (size[1] - 400) // 2
    cut = (left, top, left + 400, top + 400)

    def photo(key):
        with Image.open(BytesIO(source["pictures/" + key + ".jpg"])) as im:
            return im.crop(cut).convert("RGB")

    before, after = photo(cue["previous_picture"]), photo(cue["picture"])
    pics = Pictures(source, size)
    body, food = pics.pose(cue["frame"])
    cell = tuple(cue["vacated"])
    start = tuple(cue["committed"])
    assert cell in pics.pose(cue["previous_frame"])[0] and cell not in body
    colors = {"intended": "#23566b", "selected": "#664524"}
    for role, option in cue["options"].items():
        direction = KEYS.index(option["key"])
        region = empty_region(neighbor(start, direction), body | {start})
        assert len(region) == option["space"]
        for x, y in region - {food}:
            ImageDraw.Draw(after).rectangle(
                (x * 16, y * 16, x * 16 + 14, y * 16 + 14), fill=colors[role]
            )
    for im in (before, after):
        x, y = cell
        ImageDraw.Draw(im).rectangle(
            (x * 16 - 2, y * 16 - 2, x * 16 + 16, y * 16 + 16),
            outline="#ffe461",
            width=3,
        )

    canvas = Image.new("RGB", (842, 530), "#182027")
    pen = ImageDraw.Draw(canvas)
    title, label = ImageFont.load_default(size=22), ImageFont.load_default(size=17)
    pen.text(
        (14, 10), "Which opening did the tail just leave?", font=title, fill="white"
    )
    pen.text((14, 46), "Before the move", font=label, fill="white")
    pen.text((428, 46), "One step later", font=label, fill="white")
    canvas.paste(before, (14, 74))
    canvas.paste(after, (428, 74))
    pen.text((14, 486), "Yellow square  /  tail still here", font=label, fill="#ffe461")
    pen.text(
        (428, 481),
        "Blue  /  food and the newly empty square",
        font=label,
        fill="#9ad7f2",
    )
    pen.text((428, 505), "Brown  /  the larger opening", font=label, fill="#edbc81")
    canvas.save(HERE / "just-cleared.png")


def movie():
    size, cue = setup()
    fork = json.loads((HERE / "fork.json").read_bytes())["fresh"]["original_fork"]
    assert fork["frame"] == cue["frame"]
    archives = {
        "space_only": POCKETS / "ten-fresh.tar.xz",
        "vacated": HERE / "trial-fresh.tar.xz",
    }
    panels = []
    for role, path in archives.items():
        files = contents(path)
        pics = Pictures(files, size)
        events = count(
            pics.timeline, lambda key: files["pictures/" + key + ".jpg"], size
        )["events"]
        panels.append(
            panel(
                role, {role: {"confirmed_pickups": events}}, archive=path, viewport=size
            )
        )
    paint = painter(panels, ("Counts open squares", "Also checks the last tail square"))
    end = fork["players"]["space_only"]["next_restart_frame"]
    assert end is not None and end > cue["frame"]
    encode(
        HERE / "food-route.mp4",
        (
            paint(t, "At the same fork  /  real time")
            for t in range(cue["frame"] - 40, end + 41)
        ),
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--movie", action="store_true")
    if parser.parse_args().movie:
        movie()
    else:
        figure()
