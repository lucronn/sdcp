"""Verify three original card prints from the first different choice of location on shuffle A."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

from audit import HERE, assemble, base_for, read
from pictured_matches import CENTERS, native_point


def figure(make):
    replays = read(HERE / "replays.json")
    choices = {
        role: replays[role + "-a"]["own"]["second_choices"]
        for role in ("parent", "trial")
    }
    a, b = [next(q for q in choices[r] if q["cell"] == 4) for r in ("parent", "trial")]
    assert a["partner"] == 1 and b["partner"] == 5
    assert a["remembered_distances"]["1"] < 17 <= b["remembered_distances"]["1"]
    panels = (
        ("trial", 5.6, 1, "Seen earlier"),
        ("trial", b["seconds"], 4, "Trial chose another card"),
        ("parent", a["seconds"], 4, "Release chose its match"),
    )
    canvas = Image.new("RGB", (672, 273), "#f6f3ed")
    draw = ImageDraw.Draw(canvas)
    fonts = HERE.parents[2] / "site/fonts"
    heading = ImageFont.truetype(str(fonts / "barlow-semibold.ttf"), 18)
    detail = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 15)
    opened = {}
    bounds = []
    with TemporaryDirectory() as tmp:
        for i, (role, time, cell, label) in enumerate(panels):
            name = role + "-a"
            if name not in opened:
                archive = Path(tmp) / (name + ".tar")
                _, packets = assemble(HERE / name, base_for(name), archive)
                opened[name] = (
                    archive,
                    {round(t * 20): key for p in packets for t, key in p["recent"]},
                )
            archive, clock = opened[name]
            tick = round(time * 20)
            with tarfile.open(archive) as data:
                with Image.open(
                    BytesIO(data.extractfile("pictures/" + clock[tick] + ".jpg").read())
                ) as img:
                    x, y = native_point(*CENTERS[cell], img.size)
                    patch = (
                        img.crop((x - 72, y - 72, x + 72, y + 72))
                        .convert("RGB")
                        .resize((188, 188), Image.Resampling.NEAREST)
                    )
            x = i * 224 + 18
            canvas.paste(patch, (x, 43))
            bounds.append((x, 43, x + 188, 231))
            draw.text((x, 12), label, fill="#1b3033", font=heading)
            draw.text((x, 238), f"{time:.2f} game seconds", fill="#34454d", font=detail)
    path = HERE / "truck.png"
    if make:
        canvas.save(path)
    else:
        with Image.open(path) as published:
            assert canvas.size == published.size
            for box in bounds:
                assert (
                    canvas.crop(box).tobytes()
                    == published.convert("RGB").crop(box).tobytes()
                )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render", action="store_true")
    figure(cli.parse_args().render)
