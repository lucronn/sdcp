"""Show the original three-minute match and the first verified row of the trial."""

from functools import lru_cache
from io import BytesIO
import json
import sys
from PIL import Image, ImageDraw, ImageFont

from check_games import HERE, history, contents

sys.path.insert(0, str(HERE.parents[1] / "growing-trail/long-games"))
from replay import encode


def photos(role, name, size):
    files = contents(HERE / f"{role}-{name}.tar.xz")
    times = history(files)
    x, y = (size[0] - 320) // 2, (size[1] - 640) // 2

    @lru_cache(maxsize=8)
    def photo(key):
        with Image.open(BytesIO(files["pictures/" + key + ".jpg"])) as im:
            return im.crop((x, y, x + 320, y + 640)).convert("RGB")

    return photo, times


def first_row(sample, photo):
    cue = sample["first_clear"]
    if not cue or not cue["verified"]:
        return
    row = cue["rows"][-1]
    top = max(0, min(14, row - 4))
    keys = [cue["prior_pile_picture"], cue["piece_picture"], cue["after"]]
    labels = ["Settled pile", "Last pictured piece", "After the clear"]
    times = [cue["prior_pile_frame"], cue["piece_frame"], cue["frame"]]
    canvas = Image.new("RGB", (1000, 298), "#182027")
    pen = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=18)
    pen.text(
        (12, 8),
        "The first completed row",
        font=ImageFont.load_default(size=24),
        fill="white",
    )
    for i, (key, label, tick) in enumerate(zip(keys, labels, times, strict=True)):
        x = 12 + i * 328
        panel = photo(key).crop((0, top * 32, 320, (top + 6) * 32))
        canvas.paste(panel, (x, 80))
        pen.text((x, 47), f"{label}   {tick / 20:.2f}s", font=font, fill="white")
        if i == 1 and cue["observed_at_final_position"]:
            for y in cue["rows"]:
                if top <= y < top + 6:
                    pen.rectangle(
                        (x, 80 + 32 * (y - top), x + 319, 80 + 32 * (y - top + 1) - 1),
                        outline="#fff3b0",
                        width=2,
                    )
    text = (
        "Outlined row contains all ten blocks"
        if cue["observed_at_final_position"]
        else "Lower six rows from each original picture"
    )
    pen.text((12, 275), text, font=ImageFont.load_default(size=15), fill="#d1dfe1")
    canvas.save(HERE / "first-row.png")


def render():
    name = "original"
    result = json.loads((HERE / "games.json").read_bytes())["games"][name]
    protocol = json.loads((HERE / "protocol.json").read_bytes())
    viewport = protocol["settings"][name]["info"]["viewport"]
    readers = [photos(role, name, viewport) for role in ("control", "trial")]
    first_row(result["trial"], readers[1][0])
    events = [[c for c in result[role]["clears"]] for role in ("control", "trial")]
    size = (564, 544)
    font = ImageFont.load_default(size=17)
    title = ImageFont.load_default(size=23)

    @lru_cache(maxsize=8)
    def fit(role, tag):
        return readers[role][0](tag).resize((224, 448), Image.Resampling.NEAREST)

    # Keep the most recent delivered picture through a missing observation.
    times = [reader[1] for reader in readers]
    latest = [None, None]

    def draw(t):
        out = Image.new("RGB", size, "#182027")
        pen = ImageDraw.Draw(out)
        pen.text((14, 6), "Falling blocks", font=title, fill="white")
        pen.text((447, 8), f"{t / 20:05.2f}s", font=font, fill="#d1dfe1")
        for i, (label, x) in enumerate(
            (("Installed player", 14), ("Placement trial", 294))
        ):
            pen.text((x, 38), label, font=font, fill="white")
            latest[i] = times[i].get(t, latest[i])
            if latest[i] is not None:
                out.paste(fit(i, latest[i]), (x, 64))
            count = sum(e["rows"] for e in events[i] if e["frame"] <= t)
            pen.text((x, 518), f"Rows cleared   {count}", font=font, fill="#ffde7b")
        return out

    encode(
        HERE / "three-minutes.mp4",
        (draw(t) for t in range(1, protocol["seconds"] * 20 + 1)),
        size=size,
    )


if __name__ == "__main__":
    render()
