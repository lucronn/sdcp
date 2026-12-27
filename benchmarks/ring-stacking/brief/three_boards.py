"""Follow three real games on a shared clock, holding each picture at the verified finish."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from zipfile import ZipFile

from PIL import Image, ImageDraw, ImageOps

from play_pairs import CASES, HERE
from comparison import track
from film import font
from record import digest, read


FPS = 20
INK, LIGHT, GREEN, DIM = "#16282b", "#f6f4ee", "#006657", "#4b6060"
EXCERPTS = {
    "default": ["Never lift two rings at once."],
    "four": ["The board starts with three rings.", "… start with four rings."],
    "five": ["The board shows 3 disks.", "… until there are five disks.", "Never move two disks together."],
}


def schedule(finish):
    yield 1, 0, 33
    frame = 1
    while frame < finish:
        step, copies = (1, 2) if frame < 37 else (3, 1)
        yield frame, step / copies, copies
        frame = min(frame + step, finish)
    yield finish, 0, 61


def shot(views, frame, rate):
    canvas = Image.new("RGB", (1920, 1080), LIGHT)
    draw = ImageDraw.Draw(canvas)

    def text(x, y, words, size, color=INK, bold=False, right=False):
        face = font(size, bold)
        draw.text((x, y), words, font=face, anchor="rm" if right else "lm", fill=color)

    text(52, 53, "SDCP    /    TOWER OF HANOI", 27, GREEN, True)
    clock = f"{rate:g}× speed" if rate else "Paused"
    text(1867, 53, f"Game time   {frame/FPS:.2f} s     /     {clock}", 28, DIM, right=True)
    text(49, 131, "How many rings should I move?", 66, bold=True)
    draw.line((52, 205, 1868, 205), fill="#b7c7c2", width=2)

    for divider in (653, 1265):
        draw.line((divider, 237, divider, 401), fill="#ccd3cf", width=2)
        draw.line((divider, 885, divider, 940), fill="#ccd3cf", width=2)
    keys = []
    solved = 0
    for column, (case, view, finish) in enumerate(views):
        x = 52 + 612 * column
        current = min(frame, finish)
        image, key, card, last = view(current)
        keys.append(key)
        goal = card["requested_count"]
        done = frame >= finish
        solved += done
        visible = next(size["count"] for size in reversed(card["setup"]) if size["frame"] <= current)
        moved = sum(drop["frame"] <= current for drop in card["transfers"])
        text(x, 258, f"{goal} rings", 40, GREEN, True)
        action = "Solved" if done else last or "Waiting"
        text(x + 560, 258, action, 29, GREEN if done else DIM, True, True)
        for i, line in enumerate(EXCERPTS[case]):
            assert line.removeprefix("… ") in CASES[case]["setup"]
            text(x, 317 + i * 38, line, 29, INK, i == (0 if case == "default" else 1))

        draw.rectangle((x, 430, x + 589, 857), fill="#000000")
        if image.width > 590:
            image = ImageOps.contain(image, (590, 428), Image.Resampling.LANCZOS)
        left, top = x + (590 - image.width) // 2, 430 + (428 - image.height) // 2
        canvas.paste(image, (left, top))
        for click in card["clicks"]:
            if click["receipt"]["frame"] <= current < click["first_seen"] + 3:
                width, height = CASES[case]["viewport"]
                cx, cy = click["point"]
                draw.circle((left + cx * image.width / width, top + cy * image.height / height),
                            radius=15, outline="#60f2c3", width=3)

        if visible < goal:
            text(x, 913, f"{visible} of {goal} rings ready", 33, bold=True)
        else:
            text(x, 913, f"{moved} of {card['minimum_drops']} moves", 33, GREEN if done else INK, True)
        if done:
            text(x + 560, 913, f"{finish / FPS:.1f} s", 32, GREEN, True, True)
        draw.rectangle((x, 954, x + 589, 960), fill="#d2dcd7")
        if moved:
            draw.rectangle((x, 954, x + round(589 * moved / card["minimum_drops"]), 960), fill=GREEN)

    text(52, 1025, "Ubuntu footage    /    Each board freezes when solved", 26, DIM)
    text(1867, 1025, f"Earlier trial   0 of 3 solved        Updated player   {solved} of 3 solved",
         26, GREEN, True, True)
    return canvas, keys


def render(archive, output):
    host = "ubuntu"
    meta = read(HERE / "archives.json")["games"][host]
    assert digest(archive) == meta["sha256"]
    pairs = read(HERE / "results.json")["hosts"][host]
    views = []
    with TemporaryDirectory() as tmp, ZipFile(archive) as files:
        for name in EXCERPTS:
            pair = pairs[name]
            assert pair["passed"] and pair["gain"]
            card = pair["trial"]
            view = track(Path(files.extract(f"trial-{name}.tar.gz", tmp)), card)
            views.append((name, view, card["finished_stack"]["frame"]))
    command = ["ffmpeg", "-v", "error", "-n", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1920x1080", "-r", str(FPS), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-preset", "veryfast", "-crf", "17", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    rows = []
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for n, rate, copies in schedule(max(f for _, _, f in views)):
            canvas, keys = shot(views, n, rate)
            raw = canvas.tobytes()
            for _ in range(copies):
                encoder.stdin.write(raw)
            rows.append([n, rate, copies, *keys])
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return dict(sha256=digest(output), fps=FPS, frames=sum(row[2] for row in rows),
                source=meta["sha256"], fields=["game_frame", "rate", "copies", *EXCERPTS], rows=rows)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archive", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(render(args.archive, args.output), indent=2))
