"""Replay the two pillar trials from their original, time-stamped compositor crops."""
import json
from pathlib import Path
import tarfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render(name, output):
    trial = json.loads((HERE / "results.json").read_text())[name]
    rows = trial["rows"]
    ref = rows[1]["x"]
    frames = []
    durations = []
    heading = ImageFont.load_default(size=21)
    label = ImageFont.load_default(size=17)
    with tarfile.open(HERE / "originals.tar.gz") as archive:
        for i, row in enumerate(rows):
            with Image.open(archive.extractfile("evidence/" + row["file"])) as original:
                game = original.convert("RGB").resize((625, 400), Image.Resampling.NEAREST)
            panel = Image.new("RGB", (661, 519), "#202329")
            panel.paste(game, (18, 49))
            draw = ImageDraw.Draw(panel)
            draw.text((18, 12), "Magadeath   /   Step sideways by 16 pixels", font=heading, fill="white")
            target = 16 if i <= trial["stops"][0]["row"] else 0
            for source_x, color, y in ((ref + target, "#70f4bf", 0), (row["x"], "#ffe364", 16)):
                if source_x is not None:
                    x = 18 + round(source_x * 2.5)
                    draw.line((x, 50 + y, x, 63 + y), fill=color, width=3)
            draw.text((18, 461), f"Green mark   goal {target:+d} px", fill="#70f4bf", font=label)
            draw.text((268, 461), f'Yellow mark   pillar {row["shift"]:+d} px', fill="#ffe364", font=label)
            key = {"KeyA": "after a left step", "KeyD": "after a right step"}.get(row["key"], "keys released")
            for stop in trial["stops"]:
                if i == stop["row"]:
                    key = "stop confirmed" if stop["verified"] else "controller called the stop too late"
            if i == len(rows) - 1:
                key = "back at the starting pixel" if name == "central-round" else "controller lost the return mark"
            draw.text((18, 489), f'{max(0, row["seconds"]):.1f} s    {key}', fill="white", font=label)
            frames.append(panel)
            delay = rows[i + 1]["seconds"] - row["seconds"] if i + 1 < len(rows) else 1.8
            durations.append(max(40, round(1000 * delay)))
    frames[0].save(HERE / output, save_all=True, append_images=frames[1:], duration=durations, loop=0, optimize=True)


if __name__ == "__main__":
    render("central-round", "replay.gif")
    render("aligned-pillar", "overshoot.gif")
