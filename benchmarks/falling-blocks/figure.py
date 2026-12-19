"""Place three original, time-stamped game pictures side by side."""

from io import BytesIO
from hashlib import sha256
import json
from PIL import Image, ImageDraw, ImageFont

from measure import HERE, contents


def render():
    checks = json.loads((HERE / "outcome.json").read_bytes())
    files = contents(HERE / "baseline.tar.xz")
    timeline = {
        round(t * 20): k
        for row in json.loads(files["pictures.json"])
        for t, k in row["recent"]
    }
    picks = [(min(timeline, key=lambda f: abs(40 - f)), "First piece")]
    if checks["placements"]:
        midway = checks["placements"][len(checks["placements"]) // 2]
        placed = checks["placements"].index(midway) + 1
        picks.append((midway["frame"], f"{placed} pieces placed"))
    terminal = checks["terminal"]
    picks.append(
        (
            terminal["frame"] if terminal else max(timeline),
            "Game over" if terminal else "Final picture",
        )
    )
    canvas = Image.new("RGB", (len(picks) * 204 + 8, 460), "#182027")
    pen = ImageDraw.Draw(canvas)
    title = ImageFont.load_default(size=19)
    label = ImageFont.load_default(size=15)
    pen.text(
        (10, 9), "First three minutes with falling blocks", font=title, fill="white"
    )
    for col, (tick, caption) in enumerate(picks):
        x = 8 + col * 204
        key = timeline[tick]
        data = files["pictures/" + key + ".jpg"]
        assert sha256(data).hexdigest() == key
        with Image.open(BytesIO(data)) as im:
            area = im.crop((236, 56, 564, 704)).resize(
                (197, 389), Image.Resampling.LANCZOS
            )
            canvas.paste(area, (x, 38))
        pen.text((x, 433), f"{tick / 20:.1f}s   {caption}", font=label, fill="white")
    canvas.save(HERE / "first-game.png")


if __name__ == "__main__":
    render()
