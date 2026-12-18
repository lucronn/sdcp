"""Render seven paired original game pictures from the first completed floor-five harvest."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from results import HERE, read_picture


def font(size, bold=False):
    for face in (
        ("Arial Bold.ttf", "DejaVuSans-Bold.ttf")
        if bold
        else ("Arial.ttf", "DejaVuSans.ttf")
    ):
        try:
            return ImageFont.truetype(face, size)
        except OSError:
            pass
    return ImageFont.load_default(size=size)


def render(raw=None):
    game = HERE / "april"
    if raw is None:
        rows = json.loads(gzip.decompress((game / "run.json.gz").read_bytes()))["turns"]
        trace = json.loads((game / "harvest.json").read_bytes())
    else:
        rows = [json.loads(l) for l in (raw / "turns.jsonl").read_bytes().splitlines()]
        trace = [
            json.loads(l) for l in (raw / "harvest.jsonl").read_bytes().splitlines()
        ]
    rows = {r["frame"]: r for r in rows}
    event = next(
        t for t in trace if t["kind"] == "begin" and t["plan"][0]["floor"] == 5
    )
    plan = event["plan"]
    start = event["frame"]
    earliest = plan[0]["frame"]
    points = [s for s in plan if s["key"] != "skip"]
    frames = []
    for idx, point in enumerate(points):
        image = Image.new("RGB", (1080, 554), "#f5f3ed")
        pen = ImageDraw.Draw(image)
        ink = "#20303a"
        pen.text(
            (37, 22),
            "The maze agent remembered a harvest",
            font=font(38, True),
            fill=ink,
        )
        pen.text(
            (39, 76),
            "Two visits to the same room. Each arrow waited for the pictured result.",
            font=font(20),
            fill="#465660",
        )
        old = rows[point["frame"]]
        now = rows[start + point["frame"] - earliest]
        assert old["maze_tiles"] == now["maze_tiles"]
        for col, (row, label) in enumerate(
            ((old, "Earlier visit"), (now, "Return visit"))
        ):
            left = 38 + col * 519
            path = game / "pictures" / (row["image_sha256"] + ".jpg")
            assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
            board, hud = read_picture(path)
            assert board == row["maze_tiles"] and hud == row["hud"]
            pen.text((left, 127), label, font=font(23, True), fill=ink)
            pen.text(
                (left, 165),
                f"{hud['battery']} charge   ·   {hud['nutrients']} nutrients",
                font=font(23),
                fill=ink,
            )
            player = board.index("@")
            px, py = player % 30 + 0.5, player // 30 + 0.5
            cx, cy = (13.4, 10.0) if hud["floor"] == 5 else (px, py)
            with Image.open(path) as original:
                w, h = original.size
                cell = min(w / 30, h / 22)
                x, y = (w - 30 * cell) / 2, (h - 20 * cell) / 2
                bounds = (
                    x + (cx - 4.5) * cell,
                    y + (cy - 2.2) * cell,
                    x + (cx + 4.5) * cell,
                    y + (cy + 2.2) * cell,
                )
                scene = original.convert("RGB").resize(
                    (485, 238), Image.Resampling.NEAREST, box=bounds
                )
            edge = ImageDraw.Draw(scene)
            sx = (px - cx + 4.5) * 485 / 9
            sy = (py - cy + 2.2) * 238 / 4.4
            edge.rounded_rectangle(
                (sx - 23, sy - 23, sx + 23, sy + 23),
                radius=3,
                outline="#ffe782",
                width=2,
            )
            image.paste(scene, (left, 208))
        message = (
            f"Move {idx + 1} of {len(points) - 1}   ·   {point['key'].removeprefix('Arrow')}"
            if point["key"]
            else f"Floor {point['floor']} reached   ·   Both visits gained five charge"
        )
        pen.text(
            (39, 468),
            message,
            font=font(25, True),
            fill=("#246550" if not point["key"] else ink),
        )
        pen.text(
            (40, 511),
            "Original game pictures, one per movement turn. Playback slowed.",
            font=font(17),
            fill="#465660",
        )
        frames.append(image)
    durations = [900] * len(frames)
    durations[-1] = 2400
    frames[0].save(
        HERE / "harvest.gif",
        save_all=True,
        append_images=frames[1:],
        duration=durations,
        loop=0,
        optimize=True,
    )
    return frames


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--practice", type=Path)
    render(p.parse_args().practice)
