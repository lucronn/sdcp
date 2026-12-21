"""Make the comparison from the registered decision and the two original score pictures."""

import json
import subprocess
import sys
import tarfile
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
WIDTH, HEIGHT = 1280, 720
BG = "#102226"
FG = "#fff3d6"
DIM = "#b4c9c9"
GOLD = "#ffd56a"
TEAL = "#72dfd1"


def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def page(title, caption):
    im = Image.new("RGB", (WIDTH, HEIGHT), BG)
    d = ImageDraw.Draw(im)
    d.text((45, 26), title, font=font(47, True), fill=FG)
    d.text((47, 99), caption, font=font(25), fill=DIM)
    return im, d


def tile_box(im, index):
    w, h = im.size
    side = min(w / 30, h / 22)
    x = (w - side * 30) / 2 + (index % 30 + 0.5) * side
    y = (h - side * 20) / 2 + (index // 30 + 0.5) * side
    return x, y, side


def excerpt(im, index, cols, rows, width):
    x, y, tile = tile_box(im, index)
    box = (
        round(x - tile * cols / 2),
        round(y - tile * rows / 2),
        round(x + tile * cols / 2),
        round(y + tile * rows / 2),
    )
    view = im.crop(box)
    h = round(view.height * width / view.width)
    return view.resize((width, h), Image.Resampling.NEAREST)


def fork_page(result):
    fork = result["comparisons"]["detour"]["first_changed_reply_on_shared_picture"]
    h = fork["parent_hud"]
    im, _d = page(
        "One picture, two moves",
        f"Floor {h['floor']}   /   {h['battery']} charge left   /   {fork['frame'] / 20:.1f} game seconds",
    )
    with Image.open(HERE / "first-choice.jpg") as raw:
        from verify import PIXELS

        board, _ = PIXELS["read_picture"](HERE / "first-choice.jpg")
        view = excerpt(raw, board.index("@"), 11, 7, 655)
    im.paste(view, (46, 170))
    draw = ImageDraw.Draw(im)
    # Both arrows begin at the center of the original pictured player.
    cx, cy = 46 + view.width // 2, 170 + view.height // 2
    stride = 655 / 11
    for j, (key, color) in enumerate(
        [(fork["parent_key"], GOLD), (fork["trial_key"], TEAL)]
    ):
        dx, dy = {
            "ArrowLeft": (-1, 0),
            "ArrowDown": (0, 1),
            "ArrowUp": (0, -1),
            "ArrowRight": (1, 0),
        }[key]
        tip = (cx + int(dx * stride), cy + int(dy * stride))
        back = (tip[0] - dx * 13, tip[1] - dy * 13)
        draw.line([(cx + dx * 13, cy + dy * 13), tip], fill=color, width=6)
        draw.polygon(
            [
                tip,
                (back[0] - dy * 9, back[1] + dx * 9),
                (back[0] + dy * 9, back[1] - dx * 9),
            ],
            fill=color,
        )
        choice = result["junction_prices"][key]
        y = 190 + j * 165
        draw.text(
            (750, y),
            ("Installed" if j == 0 else "Trial") + "  ·  " + key[5:].lower(),
            font=font(30, True),
            fill=color,
        )
        draw.text(
            (750, y + 48),
            f"{choice['exit_charge']} charge at the exit",
            font=font(32, True),
            fill=FG,
        )
        draw.text(
            (750, y + 95),
            f"{round(100 * choice['catch_forecast'])}% catch estimate",
            font=font(25),
            fill=DIM,
        )
    draw.text(
        (46, 628),
        "Exit charge counts stationary batteries. The catch estimate looks five moves ahead.",
        font=font(25),
        fill=DIM,
    )
    return im


def wall_page(result):
    im, d = page(
        "One wall, seen twice",
        "A yellow mark briefly covered one square. The first reading called it open floor.",
    )
    cell = result["wall_cell"]
    for x, frame, label in [(48, 3824, "On entry"), (663, 3840, "0.8 seconds later")]:
        with Image.open(HERE / f"wall-{frame}.jpg") as raw:
            view = excerpt(raw, cell, 9, 5, 560)
        im.paste(view, (x, 181))
        center = (x + view.width / 2, 181 + view.height / 2)
        half = 560 / 9 / 2
        d.rectangle(
            (center[0] - half, center[1] - half, center[0] + half, center[1] + half),
            outline=GOLD,
            width=4,
        )
        d.text((x, 518), label, font=font(31, True), fill=FG)
    d.text(
        (47, 610),
        "The wall check raised the budget on three retries. All 2,999 replayed controls stayed the same.",
        font=font(24),
        fill=DIM,
    )
    return im


def score_page(result):
    im, d = page(
        "What the players scored", "Ten minutes on the same April 17 practice maze."
    )
    for x, role, label in [
        (46, "installed", "Installed"),
        (667, "detour", "Priced detour"),
    ]:
        g = result["games"][role]
        with (
            tarfile.open(HERE / f"2026-04-17-{role}.tar.xz") as archive,
            Image.open(BytesIO(archive.extractfile("best.jpg").read())) as raw,
        ):
            raw.thumbnail((568, 340))
            im.paste(raw, (x, 154))
        d.text((x, 515), label, font=font(25), fill=DIM)
        d.text((x, 552), f"{g['peak']['score']} points", font=font(49, True), fill=FG)
        d.text(
            (x, 625),
            f"Floor {g['peak']['floor']}  ×  {g['peak']['nutrients']} food",
            font=font(25),
            fill=DIM,
        )
    return im


def fork_sequence(result):
    from verify import PIXELS

    fork = result["comparisons"]["detour"]["first_changed_reply_on_shared_picture"]
    center = PIXELS["read_picture"](HERE / "first-choice.jpg")[0].index("@")
    shots = {}
    for role in ("installed", "detour"):
        with tarfile.open(HERE / f"2026-04-17-{role}.tar.xz") as archive:
            for f in range(fork["frame"] - 4, fork["frame"] + 13, 4):
                shots[role, f] = archive.extractfile(f"wall-{f}.jpg").read()
    for f in range(fork["frame"] - 4, fork["frame"] + 13, 4):
        im, d = page(
            "Around the same corner",
            "Original game pictures, shown at one-third speed.",
        )
        for x, role, title, color in [
            (48, "installed", "Installed", GOLD),
            (665, "detour", "Trial", TEAL),
        ]:
            data = shots[role, f]
            pos = PIXELS["read_picture"](BytesIO(data))[0].index("@")
            with Image.open(BytesIO(data)) as raw:
                view = excerpt(raw, center, 11, 7, 560)
            im.paste(view, (x, 182))
            side = view.width / 11
            cx = x + view.width / 2 + (pos % 30 - center % 30) * side
            cy = 182 + view.height / 2 + (pos // 30 - center // 30) * side
            d.rectangle(
                (cx - side / 2, cy - side / 2, cx + side / 2, cy + side / 2),
                outline=color,
                width=4,
            )
            d.text((x, 559), title, font=font(30, True), fill=color)
        seconds = result["first_rejoined"]["seconds_after"]
        d.text(
            (48, 630),
            f"Left then down. Down then left. Both returned to the same picture after {seconds:.1f} game seconds.",
            font=font(24),
            fill=DIM,
        )
        yield im, 0.6


def render(output):
    result = json.loads((HERE / "2026-04-17.json").read_bytes())
    with TemporaryDirectory() as work:
        root = Path(work)
        frames = [
            (fork_page(result), 5),
            *fork_sequence(result),
            (wall_page(result), 4),
            (score_page(result), 4),
        ]
        listing = []
        for i, (im, seconds) in enumerate(frames):
            name = f"{i}.png"
            im.save(root / name)
            listing += [f"file '{name}'", f"duration {seconds}"]
        listing.append(f"file '{name}'")
        (root / "frames.txt").write_text("\n".join(listing) + "\n")
        subprocess.run(
            [
                "ffmpeg",
                "-v",
                "error",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                "frames.txt",
                "-vf",
                "fps=24,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-threads",
                "2",
                "-movflags",
                "+faststart",
                "-t",
                "16",
                str(output.resolve()),
            ],
            cwd=root,
            check=True,
        )


if __name__ == "__main__":
    render(Path(sys.argv[1]))
