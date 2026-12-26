"""Render the matched July decision pictures and the three paired scorecards."""

import json
import subprocess
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from play import HERE

W, H, FPS = 1280, 720, 10
BG, FG, DIM, PANEL = "#101820", "#f3f4ed", "#a8b8c4", "#182532"
COLORS = ("#a9c7ff", "#84e0ae")


def font(size, bold=False):
    family = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(HERE.parents[2] / "site/fonts" / family), size)


def canvas(title, subtitle):
    im = Image.new("RGB", (W, H), BG)
    d = ImageDraw.Draw(im)
    d.text((45, 28), title, font=font(48, True), fill=FG)
    d.text((47, 96), subtitle, font=font(29), fill=DIM)
    return im, d


def crop(raw, start, flower):
    with Image.open(raw) as img:
        w, h = img.size
        size = min(h / 22, w / 30)
        left, top = (w - 30 * size) / 2, (h - 20 * size) / 2
        x = ((start % 30 + flower % 30) / 2 + 0.5) * size + left
        y = ((start // 30 + flower // 30) / 2 + 0.5) * size + top
        return img.crop(
            (round(x - 5 * size), round(y - 3 * size), round(x + 5 * size), round(y + 3 * size))
        ).resize((555, 333), Image.Resampling.NEAREST)


def render(output):
    report = json.loads((HERE / "results.json").read_text())
    july = report["july"]
    event = json.loads((HERE / "replay.json").read_text())["july"]["pairs"][0]
    assert july["earlier_arrival"] and event["outcome"] == "walk"
    output.parent.mkdir(parents=True, exist_ok=True)
    encoder = subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pix_fmt",
            "rgb24",
            "-s",
            f"{W}x{H}",
            "-r",
            str(FPS),
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ],
        stdin=subprocess.PIPE,
    )

    def hold(im, frames):
        data = im.tobytes()
        for _ in range(frames):
            encoder.stdin.write(data)

    try:
        for i, (old, new) in enumerate(
            zip(july["window"]["parent"], july["window"]["trial"], strict=True)
        ):
            im, d = canvas(
                "One decision earlier",
                f"{len(event['paths'])} possible flower positions. Every shortest route starts down.",
            )
            for j, (who, item) in enumerate([("parent", old), ("trial", new)]):
                x = 45 + j * 615
                d.rounded_rectangle((x, 163, x + 581, 592), radius=10, fill=PANEL)
                d.text(
                    (x + 14, 175),
                    ("Selected notebook", "Early-arrow trial")[j],
                    font=font(30, True),
                    fill=COLORS[j],
                )
                raw = HERE / "records" / ("july-" + who) / item["jpeg"]
                assert sha256(raw.read_bytes()).hexdigest() + ".jpg" == item["jpeg"]
                im.paste(crop(raw, event["player"], event["flower"]), (x + 13, 224))
                distance = abs(item["player"] % 30 - event["player"] % 30) + abs(
                    item["player"] // 30 - event["player"] // 30
                )
                text = (
                    "Waited" if not item["key"] else "Sent " + item["key"].removeprefix("Arrow").lower()
                )
                d.text((x + 13, 604), text, font=font(33, True), fill=COLORS[j])
                distance_text = (
                    "Starting square"
                    if distance == 0
                    else f"{distance} " + ("tile" if distance == 1 else "tiles") + " from start"
                )
                d.text((x + 14, 558), distance_text, font=font(23), fill=FG)
            d.text(
                (47, 670),
                f"Game clock  {old['frame'] / 20:.1f} s     ·     Original camera pictures, slowed for playback",
                font=font(23),
                fill=DIM,
            )
            hold(im, 27 if i in (0, 3) else 18)
        finish = report["october"]["last_five_pictures"]
        for i, (old, new) in enumerate(zip(finish["parent"], finish["trial"], strict=True)):
            im, d = canvas(
                "One more flower before time ran out", "October maze  ·  45-second practice game"
            )
            for j, (who, item) in enumerate([("parent", old), ("trial", new)]):
                x = 45 + j * 615
                d.rounded_rectangle((x, 163, x + 581, 592), radius=10, fill=PANEL)
                d.text(
                    (x + 14, 175),
                    ("Selected notebook", "Early-arrow trial")[j],
                    font=font(30, True),
                    fill=COLORS[j],
                )
                raw = HERE / "records" / ("october-" + who) / item["jpeg"]
                assert sha256(raw.read_bytes()).hexdigest() + ".jpg" == item["jpeg"]
                anchor = finish[who][0]["player"]
                im.paste(crop(raw, anchor, anchor), (x + 13, 224))
                hud = item["hud"]
                d.text(
                    (x + 14, 558),
                    f"Floor {hud['floor']}  ×  {hud['nutrients']} nutrients",
                    font=font(23),
                    fill=FG,
                )
                d.text((x + 13, 604), f"{hud['score']} points", font=font(33, True), fill=COLORS[j])
            d.text(
                (47, 670),
                f"Game clock  {old['frame'] / 20:.1f} s     ·     Original camera pictures, slowed for playback",
                font=font(23),
                fill=DIM,
            )
            hold(im, 18 if i == 4 else 10)
        im, d = canvas("Did it score more?", "Highest score visible during each matched practice game")
        d.text((62, 185), "Daily maze", font=font(26), fill=DIM)
        d.text((540, 185), "Selected notebook", font=font(26), fill=COLORS[0])
        d.text((922, 185), "Early-arrow trial", font=font(26), fill=COLORS[1])
        for i, (key, name) in enumerate(
            [
                ("july", "July 23  ·  30 s"),
                ("april", "April 9  ·  45 s"),
                ("october", "October 17  ·  45 s"),
            ]
        ):
            y = 255 + 105 * i
            d.line((55, y - 14, 1220, y - 14), fill=PANEL, width=3)
            d.text((62, y), name, font=font(34), fill=FG)
            for x, who, color in [(540, "parent", COLORS[0]), (922, "trial", COLORS[1])]:
                d.text((x, y), str(report[key]["players"][who]["peak"]), font=font(41, True), fill=color)
        d.text((62, 622), "Blarglike  ·  Local organizer practice", font=font(26), fill=DIM)
        hold(im, 43)
    finally:
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
