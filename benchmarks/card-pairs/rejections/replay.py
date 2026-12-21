"""Show both runs on the same clock using original frames from the game archives."""

import argparse
import json
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent), str(HERE.parents[1] / "animated-number-merge")]
from movie import font, video_writer

from film import frames


def render(archives, output, story):
    scenes = json.loads(story.read_bytes())
    with video_writer(output) as stream:
        for scene in scenes:
            ticks = list(
                range(scene["start"], scene["end"] + 1, scene.get("stride", 1))
            )
            ticks += [ticks[-1]] * scene["hold"]
            crop = tuple(scene["crop"])
            panels = []
            for name in scene["archives"]:
                photos = frames(archives / (name + ".tar.gz"), set(ticks), crop)
                panels.append(
                    {
                        t: im.resize((570, 475), Image.Resampling.LANCZOS)
                        for t, im in photos.items()
                    }
                )
            base = Image.new("RGB", (1280, 720), "#11272b")
            draw = ImageDraw.Draw(base)
            draw.text((38, 19), scene["heading"], font=font(36, True), fill="#fff7e5")
            for x, label, color in [
                (40, scene.get("left_label", "First trial"), "#ffd486"),
                (666, scene.get("right_label", "Repair"), "#83e2ce"),
            ]:
                draw.text((x, 83), label, font=font(25, True), fill=color)
            draw.text((40, 618), scene["caption"], font=font(24), fill="#fff7e5")
            for t in ticks:
                im = base.copy()
                for x, photos in zip((40, 666), panels, strict=True):
                    im.paste(photos[t], (x, 120))
                ImageDraw.Draw(im).text(
                    (40, 663),
                    f"{scene['board']}  ·  {t / 20:.2f} s on both game clocks",
                    font=font(19),
                    fill="#a7c4bf",
                )
                stream.write(im.tobytes())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("--story", type=Path, default=HERE / "story.json")
    render(**vars(parser.parse_args()))
