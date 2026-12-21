"""Render the annotated replay using the original organizers' archived pictures."""

import argparse
import json
import sys
import tarfile
import textwrap
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "animated-number-merge"))
from movie import font, video_writer


def frames(archive, ticks, crop):
    with tarfile.open(archive) as src:
        packets = json.load(src.extractfile("pictures.json"))
        index = {
            round(t * 20): h
            for p in packets
            for t, h in [*p["recent"], (p["seconds"], p["image"])]
        }
        keys = {index[t] for t in ticks}
        found = {}
        for part in src:
            key = Path(part.name).stem
            if part.name.startswith("pictures/") and key in keys:
                with Image.open(BytesIO(src.extractfile(part).read())) as im:
                    found[key] = im.convert("RGB").crop(crop).resize(
                        (696, 580), Image.Resampling.LANCZOS
                    )
    return {t: found[index[t]] for t in ticks}


def render(sources, output):
    story = json.loads((HERE / "story.json").read_bytes())
    needed = {}
    for scene in story:
        scene["ticks"] = (
            list(range(scene["from"], scene["to"] + 1, scene.get("stride", 1)))
            + [scene["to"]] * scene["hold"]
        )
        scene["window"] = (scene["game"], tuple(scene.get("crop", (0, 0, 960, 800))))
        needed.setdefault(scene["window"], set()).update(scene["ticks"])
    photos = {
        (g, crop): frames(sources / (g + ".tar.gz"), ticks, crop)
        for (g, crop), ticks in needed.items()
    }
    dark = "#11282a"
    paper = "#fff8e7"
    mint = "#85dfc9"
    muted = "#c3d4ce"
    gold = "#ffd277"
    with video_writer(output) as stream:
        for s in story:
            panel = Image.new("RGB", (1280, 720), dark)
            paint = ImageDraw.Draw(panel)
            paint.text(
                (40, 25),
                "Remembering a card after it turns over",
                font=font(40, True),
                fill=paper,
            )
            paint.text((780, 115), s["label"], font=font(21, True), fill=mint)
            y = 182
            for line in textwrap.wrap(s["heading"], width=19):
                paint.text((780, y), line, font=font(41, True), fill=paper)
                y += 50
            y += 18
            for line in textwrap.wrap(s["body"], width=32):
                paint.text((781, y), line, font=font(26), fill=muted)
                y += 38
            paint.text((781, 598), s["caption"], font=font(19), fill=mint)
            for tick in s["ticks"]:
                page = panel.copy()
                page.paste(photos[s["window"]][tick], (40, 94))
                draw = ImageDraw.Draw(page)
                if "mark" in s:
                    x, y = s["mark"]
                    left, top, right, bottom = s["window"][1]
                    x = 40 + (x - left) * 696 / (right - left)
                    y = 94 + (y - top) * 580 / (bottom - top)
                    draw.rounded_rectangle(
                        (x - 27, y - 27, x + 27, y + 27),
                        radius=8,
                        outline=gold,
                        width=3,
                    )
                draw.text(
                    (780, 640),
                    f"{tick / 20:.2f} s   game clock",
                    font=font(22),
                    fill=gold,
                )
                stream.write(page.tobytes())


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("sources", type=Path)
    p.add_argument("output", type=Path)
    render(**vars(p.parse_args()))
