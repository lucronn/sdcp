"""Render the first newly confirmed September dig from the original 20 Hz pictures."""

import argparse
import json
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def font(size, bold=False):
    names = (
        Path("/usr/share/fonts/truetype/dejavu")
        / ("DejaVuSans-Bold.ttf" if bold else "DejaVuSans.ttf"),
        Path("/System/Library/Fonts/Supplemental")
        / ("Arial Bold.ttf" if bold else "Arial.ttf"),
    )
    return ImageFont.truetype(str(next(p for p in names if p.is_file())), size)


def render(run, output):
    history = json.loads((HERE / "september/history.json").read_bytes())
    example = history["newly_confirmed"][0]
    click, first, second = example["pictures"]
    start, end = click["frame"], second["frame"]
    packets = json.loads((run / "pictures.json").read_bytes())
    keys = {round(t * 20): key for p in packets for t, key in p["recent"]}
    for sample in example["pictures"]:
        assert sample["image"] == keys[sample["frame"]]
    x, y = example["point"]
    ink, muted, green, paper = "#183432", "#50605b", "#1b6146", "#f7f6ef"
    heading, sub, body = font(40, True), font(30, True), font(24)

    def source(tick):
        with Image.open(run / "pictures" / (keys[tick] + ".jpg")) as im:
            return im.convert("RGB")

    def crop(im, rect, size):
        sx, sy = im.width / 960, im.height / 540
        l, t, r, b = rect
        return im.crop(
            (round(l * sx), round(t * sy), round(r * sx), round(b * sy))
        ).resize(size, Image.Resampling.NEAREST)

    def card(title):
        frame = Image.new("RGB", (1280, 720), paper)
        draw = ImageDraw.Draw(frame)
        draw.text((32, 19), title, font=heading, fill=ink)
        return frame, draw

    def current(tick):
        im = source(tick)
        frame, d = card("When did the dig finish?")
        frame.paste(im.resize((827, 465), Image.Resampling.LANCZOS), (22, 96))
        cx, cy = 22 + x * 827 / 960, 96 + y * 465 / 540
        d.rectangle((cx - 15, cy - 15, cx + 15, cy + 15), outline="#ffe470", width=3)
        d.text((872, 126), "Clicked block", font=sub, fill=ink)
        frame.paste(crop(im, (x - 28, y - 28, x + 28, y + 28), (180, 180)), (878, 181))
        d.text((872, 401), "Stone balance", font=sub, fill=ink)
        frame.paste(crop(im, (646, 494, 808, 528), (340, 71)), (878, 455))
        d.text((27, 595), f"Game clock   {tick / 20:.2f} s", font=sub, fill=ink)
        d.text(
            (27, 647),
            "The yellow outline marks the rock requested at 3.40 s.",
            font=body,
            fill=muted,
        )
        return frame

    frame, d = card("One dig. Two pictures of the result.")
    for i, sample in enumerate(example["pictures"]):
        im = source(sample["frame"])
        left = 35 + i * 416
        d.text(
            (left, 108),
            ("Click" if i == 0 else "Previous picture" if i == 1 else "Next decision"),
            font=sub,
            fill=ink,
        )
        d.text((left, 156), f"{sample['frame'] / 20:.2f} s", font=body, fill=muted)
        frame.paste(crop(im, (x - 28, y - 28, x + 28, y + 28), (208, 208)), (left, 211))
        frame.paste(crop(im, (646, 494, 808, 528), (354, 74)), (left, 440))
    d.text(
        (34, 558),
        "The rock has cleared and stone has risen in both later pictures.",
        font=sub,
        fill=ink,
    )
    d.text(
        (34, 623),
        f"In this two-minute game the recorder could verify {len(history['updated'])} digs. Previously it could verify {len(history['original'])}.",
        font=body,
        fill=green,
    )
    shots = (
        [(current(start), 48)]
        + [(current(f), 10) for f in range(start + 1, end + 1)]
        + [(frame, 152)]
    )
    with subprocess.Popen(
        [
            "ffmpeg",
            "-v",
            "error",
            "-y",
            "-f",
            "rawvideo",
            "-pixel_format",
            "rgb24",
            "-video_size",
            "1280x720",
            "-framerate",
            "20",
            "-i",
            "-",
            "-an",
            "-c:v",
            "libx264",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ],
        stdin=subprocess.PIPE,
    ) as proc:
        for picture, repeats in shots:
            data = picture.tobytes()
            for _ in range(repeats):
                proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("output", type=Path)
    render(**vars(cli.parse_args()))
