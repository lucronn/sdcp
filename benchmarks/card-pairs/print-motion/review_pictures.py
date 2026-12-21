"""Render every attempted pair at fixed camera offsets, without consulting a scorer."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
CARDS = HERE.parent
sys.path.insert(0, str(CARDS / "first-reveal"))
from audit import assemble
from pictured_matches import CENTERS, native_point

SHUFFLES = {
    "e": ("2027-01-11", "printed-pairs-jan11-e"),
    "f": ("2027-01-18", "printed-pairs-jan18-f"),
}
ORDER = ("parent-e", "trial-e", "trial-f", "parent-f")
OFFSETS = (6, 14, 20, 34, 52)


def sources(name):
    role, board = name.split("-")
    base = HERE / ("parent-" + board) / "capture.tar.gz" if role == "trial" else None
    return HERE / name, base


def board_clicks(turns, size):
    centers = [native_point(x, y, size) for x, y in CENTERS]
    clicks = []
    for row, following in zip(turns, turns[1:]):
        if row["tool"] != "click":
            continue
        ack = following["previous"]
        assert ack["tool"] == "click" and ack["ok"] is True
        assert not any(ack.get(k) for k in ("replaced", "dropped", "error"))
        x, y = row["params"]["x"], row["params"]["y"]
        cells = [
            i
            for i, (cx, cy) in enumerate(centers)
            if abs(cx - x) < 10 and abs(cy - y) < 10
        ]
        if not clicks:
            assert not cells
            clicks.append(None)
        else:
            (cell,) = cells
            clicks.append((row["frame"], cell))
    return clicks[1:]


def sheet(name, render=False):
    font = ImageFont.truetype(
        str(CARDS.parents[1] / "site/fonts/barlow-semibold.ttf"), 15
    )
    with TemporaryDirectory() as temp:
        archive = Path(temp) / "full.tar"
        files, packets = assemble(*sources(name), archive)
        clock = {round(20 * t): key for p in packets for t, key in p["recent"]}
        size = packets[0]["info"]["width"], packets[0]["info"]["height"]
        centers = [native_point(x, y, size) for x, y in CENTERS]
        rows = [json.loads(line) for line in files["turns.jsonl"].splitlines()]
        clicks = board_clicks(rows, size)
        attempts = list(zip(clicks[::2], clicks[1::2]))
        canvas = Image.new("RGB", (968, 64 + 92 * len(attempts)), "#f6f3ed")
        draw = ImageDraw.Draw(canvas)
        draw.text(
            (10, 6),
            name + "   ·   Original pictures after the second click",
            fill="#152d33",
            font=font,
        )
        draw.text((10, 34), "Attempt", fill="#34454d", font=font)
        for j, offset in enumerate(OFFSETS):
            draw.text(
                (120 + j * 170, 34),
                f"+{offset / 20:.2f} seconds",
                fill="#34454d",
                font=font,
            )
        boxes = []
        with tarfile.open(archive) as bundle:
            for ordinal, ((first, a), (second, b)) in enumerate(attempts, 1):
                top = 56 + (ordinal - 1) * 92
                draw.text(
                    (10, top + 10),
                    f"{ordinal}   {second / 20:.1f}s",
                    fill="#152d33",
                    font=font,
                )
                draw.text((10, top + 34), f"Cells {a}, {b}", fill="#34454d", font=font)
                for j, offset in enumerate(OFFSETS):
                    tick = min(second + offset, max(clock))
                    jpeg = bundle.extractfile("pictures/" + clock[tick] + ".jpg").read()
                    with Image.open(BytesIO(jpeg)) as frame:
                        for k, cell in enumerate((a, b)):
                            x, y = centers[cell]
                            square = frame.convert("RGB").crop(
                                (x - 60, y - 60, x + 60, y + 60)
                            )
                            left = 108 + j * 170 + k * 79
                            canvas.paste(
                                square.resize((76, 76), Image.Resampling.LANCZOS),
                                (left, top),
                            )
                            boxes.append((left, top, left + 76, top + 76))
        dest = HERE / name / "attempts.png"
        if render:
            canvas.save(dest)
        else:
            with Image.open(dest) as original:
                assert original.size == canvas.size
                assert all(
                    original.convert("RGB").crop(b).tobytes()
                    == canvas.crop(b).tobytes()
                    for b in boxes
                )
        return attempts


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--render", action="store_true")
    cli.add_argument("games", nargs="*", default=ORDER)
    args = cli.parse_args()
    for game in args.games:
        print(game, sheet(game, args.render))
