"""Render the two scouting decisions and the measured outcomes from the original game pictures."""

import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONT = HERE.parents[2] / "site/fonts"
FPS = 10
SIZE = (1280, 720)
INK, DIM, PAPER = "#eff3f4", "#aac0c5", "#122329"
COLORS = ("#ffdb84", "#87e8dd")


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(FONT / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def read(path):
    return json.loads(path.read_bytes())


class Run:
    def __init__(self, folder, result):
        self.folder = folder
        self.result = result
        packets = read(folder / "pictures.json")
        self.frames = {round(time * 20): key for packet in packets for time, key in packet["recent"]}

    def picture(self, tick):
        with Image.open(self.folder / "pictures" / (self.frames[tick] + ".jpg")) as image:
            return image.convert("RGB")


def render(root, output):
    results = read(HERE / "results.json")
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1280x720", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast",
               "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    cues, frames = {}, 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def send(card, count=1):
            nonlocal frames
            pixels = card.tobytes()
            for _ in range(count):
                encoder.stdin.write(pixels)
            frames += count

        for name, pair in results["pairs"].items():
            month = {"aug": "August", "nov": "November"}[name]
            runs = [Run(root / (name + "-" + role), pair[role]) for role in ("released", "trial")]
            change = pair["first_different"]
            if change:
                tick_of_interest = change["frame"]
            else:
                tick_of_interest = pair["released"]["dig_frames"][0]
            cues[name] = frames / FPS
            first = max(4, tick_of_interest - 40)
            last = min(max(runs[0].frames), tick_of_interest + 104)
            for tick in range(first, last + 1, 2):
                label = pair["previous_label"]
                if label and tick == label["frame"]:
                    cues[name + "_label"] = frames / FPS
                    card = Image.new("RGB", SIZE, PAPER)
                    pen = ImageDraw.Draw(card)
                    pen.text((40, 34), "Both players had already found a generator", font=font(40, True), fill=INK)
                    pen.text((42, 102), f'{month}    /    {tick / 20:.1f} game seconds', font=font(26), fill=DIM)
                    x, y = label["pointer"]
                    with runs[0].picture(tick) as image:
                        box = (max(0, x-60), max(0, y-37), min(image.width, x+490), min(image.height, y+174))
                        detail = image.crop(box)
                        detail.thumbnail((550, 211))
                        detail = detail.resize((detail.width * 2, detail.height * 2), Image.Resampling.NEAREST)
                    card.paste(detail, ((SIZE[0]-detail.width)//2, 208))
                    send(card, 32)
                pause = bool(change and tick == tick_of_interest)
                card = Image.new("RGB", SIZE, PAPER)
                pen = ImageDraw.Draw(card)
                pen.text((34, 22), "Mine now or keep looking?", font=font(44, True), fill=INK)
                caption = "First different move" if pause else "Same starting map"
                pen.text((36, 85), f"{month}    /    {caption}    /    {tick / 20:.1f} game seconds",
                         font=font(24), fill=DIM)
                for index, (role, run) in enumerate(zip(("released", "trial"), runs, strict=True)):
                    left = 36 + index * 624
                    pen.text((left, 147), ("Released player", "Scouting trial")[index], font=font(29, True), fill=INK)
                    with run.picture(tick) as image:
                        # Show the excavated area and nearby tooltips at a readable scale.
                        crop = (195, 195, 1165, 820)
                        view = image.crop(crop).resize((582, 375), Image.Resampling.LANCZOS)
                    card.paste(view, (left, 199))
                    if pause:
                        move = change[role]
                        params = move["params"]
                        if {"x", "y"} <= params.keys():
                            x = left + round((params["x"] - crop[0]) * .6)
                            y = 199 + round((params["y"] - crop[1]) * .6)
                            if left <= x <= left + 582 and 199 <= y <= 574:
                                pen.ellipse((x-13, y-13, x+13, y+13), outline=COLORS[index], width=4)
                        caption = {"move":"Inspect a tile", "click":"Click a tile", "skip":"Wait"}.get(move["tool"], move["tool"])
                        pen.text((left, 596), caption, font=font(29, True), fill=COLORS[index])
                    else:
                        digs = bisect_right(run.result["dig_frames"], tick)
                        pen.text((left, 596), f"Confirmed digs   {digs}", font=font(26), fill=COLORS[index])
                if pause:
                    cues[name + "_decision"] = frames / FPS
                send(card, 24 if pause else 1)
            generators = [[payment for payment in run.result["purchases"] if payment["recipe"] == "power"]
                          for run in runs]
            count = min(2, len(generators[0]), len(generators[1]))
            if count:
                cues[name + "_generator"] = frames / FPS
                card = Image.new("RGB", SIZE, PAPER)
                pen = ImageDraw.Draw(card)
                ordinal = "first" if count == 1 else "second"
                pen.text((34, 22), f"When each {ordinal} generator was paid for", font=font(39, True), fill=INK)
                pen.text((36, 85), f"{month}   /   Each side shows its own game clock", font=font(24), fill=DIM)
                for index, (run, payments) in enumerate(zip(runs, generators, strict=True)):
                    left = 36 + index * 624
                    payment = payments[count - 1]
                    tick = payment["observed_frame"]
                    title = ("Released player", "Scouting trial")[index]
                    pen.text((left, 150), f"{title}    /    {tick / 20:.1f} s", font=font(29, True), fill=COLORS[index])
                    with run.picture(tick) as image:
                        panel = image.crop((185, 250, 1195, 825)).resize((582, 332), Image.Resampling.LANCZOS)
                        balance = image.crop((1075, 825, 1420, 895)).resize((345, 70))
                    card.paste(panel, (left, 199))
                    card.paste(balance, (left, 536))
                    pen.text((left, 633), f'Stone went from {payment["stone"]} to {payment["stone_after"]}',
                             font=font(25), fill=INK)
                send(card, 42)
        cues["results"] = frames / FPS
        card = Image.new("RGB", SIZE, PAPER)
        pen = ImageDraw.Draw(card)
        pen.text((36, 32), "After 90 seconds on each map", font=font(44, True), fill=INK)
        columns = (50, 435, 690, 900)
        for x, title in zip(columns, ("Game", "First dig", "Blocks dug", "Paid buildings"), strict=True):
            pen.text((x, 145), title, font=font(27, True), fill=DIM)
        y = 215
        for name, pair in results["pairs"].items():
            for role, title, color in (("released", "Released player", COLORS[0]), ("trial", "Scouting trial", COLORS[1])):
                r = pair[role]
                values = [f'{"August" if name == "aug" else "November"}   /   {title}',
                          f'{r["first_dig_s"]:.1f} s' if r["first_dig_s"] is not None else "Unconfirmed",
                          str(r["excavations"]), str(len(r["purchases"]))]
                for x, value in zip(columns, values, strict=True):
                    pen.text((x, y), value, font=font(29), fill=color)
                y += 76
            y += 26
        pen.text((50, 624), "Counts come from the recorded game pictures.", font=font(23), fill=DIM)
        send(card, 52)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The video encoder failed")
    (output.parent / "film.json").write_text(json.dumps(dict(cues=cues, seconds=frames / FPS), indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.originals, args.output)
