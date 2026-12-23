"""Show what each player does on the first decision after an accepted reversal."""

from argparse import ArgumentParser
from io import BytesIO
from math import hypot
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film import BG, BODY, GREEN, KEYS, LIGHT, SMALL, SUBTLE, TITLE, photo, read, steering, turns


def play_frame(root, course, witness, rows, frame):
    screen = Image.new("RGB", (1200, 660), BG)
    draw = ImageDraw.Draw(screen)
    draw.text((26, 17), f"One more decision on course {course.upper()}", font=TITLE, fill=LIGHT)
    draw.text((1174, 27), f"{frame / 20:.1f} s", font=BODY, fill=SUBTLE, anchor="ra")
    for x, name, title in ((24, "clearance", "Earlier steering trial"), (612, "held", "Hold the last turn")):
        row = rows[name][frame]
        raw = photo(root / f"fresh-{course}-{name}" / "decision-pictures", row["image_sha256"])
        with Image.open(BytesIO(raw)) as camera:
            scale = camera.width / 200
            cx, cy = [(v + 0.5) * scale for v in witness["ship"]]
            left = max(0, min(camera.width - 720, round(cx) - 360))
            top = max(0, min(camera.height - 480, round(cy) - 240))
            crop = camera.crop((left, top, left + 720, top + 480)).resize((564, 376), Image.Resampling.LANCZOS)
        screen.paste(crop, (x, 116))
        draw.text((x, 76), title, font=BODY, fill=LIGHT)
        keys = steering(row)
        text = " + ".join(KEYS[k] for k in keys) or "no movement"
        draw.text((x, 512), text, font=TITLE, fill=GREEN)
        if frame == witness["frame"] and keys:
            dx = int("d" in keys) - int("a" in keys)
            dy = int("s" in keys) - int("w" in keys)
            length = hypot(dx, dy)
            if length:
                ux, uy = dx / length, dy / length
                sx, sy = x + (cx - left) * 564 / 720, 116 + (cy - top) * 376 / 480
                px, py = sx + 50 * ux, sy + 50 * uy
                draw.line((sx + 18 * ux, sy + 18 * uy, px, py), fill=GREEN, width=4)
                draw.polygon(
                    (
                        (px, py),
                        (px - 11 * ux - 6 * uy, py - 11 * uy + 6 * ux),
                        (px - 11 * ux + 6 * uy, py - 11 * uy - 6 * ux),
                    ),
                    fill=GREEN,
                )
    issued = witness["prior_frame"] / 20
    draw.text((24, 584), f"Both players started the turn at {issued:.1f} s.", font=BODY, fill=LIGHT)
    draw.text(
        (24, 621),
        "The organizer accepted it. The next decision came 0.2 seconds later.",
        font=SMALL,
        fill=SUBTLE,
    )
    return screen.tobytes()


def end_card(result):
    screen = Image.new("RGB", (1200, 660), BG)
    draw = ImageDraw.Draw(screen)
    draw.text((31, 29), "Two minutes on each new course", font=TITLE, fill=LIGHT)
    labels = (("released", "Released player"), ("clearance", "Earlier trial"), ("held", "Held turn"))
    for y, course in ((224, "e"), (355, "f")):
        draw.text((35, y), f"Course {course.upper()}", font=BODY, fill=LIGHT)
    for i, (key, title) in enumerate(labels):
        x = 265 + 300 * i
        draw.text((x, 133), title, font=BODY, fill=SUBTLE)
        for y, course in ((224, "e"), (355, "f")):
            run = result["courses"][course]["arms"][key]
            draw.text((x, y - 10), f"${run['sum_across_games']:,}", font=TITLE, fill=GREEN)
            loss = run["first_loss"]
            if loss:
                draw.text((x, y + 38), f"First loss {loss['seconds']:.1f} s", font=SMALL, fill=SUBTLE)
        draw.text((x, 477), f"${result['cash'][key]:,}", font=TITLE, fill=LIGHT)
    draw.text((35, 484), "Total", font=BODY, fill=LIGHT)
    verdict = "Advance to a longer flight" if result["advance"] else "Keep the released player"
    draw.text((35, 586), verdict, font=TITLE, fill=GREEN)
    return screen.tobytes()


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("results", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    result = read(args.results)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1200x660",
        "-r",
        "5",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(args.output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as proc:
        for c, value in result["courses"].items():
            witness = value["first_hold"]
            if witness is None:
                continue
            table = {
                a: {r["frame"]: r for r in turns(args.root / f"fresh-{c}-{a}")} for a in ("clearance", "held")
            }
            pivot = witness["frame"]
            for f in range(max(4, pivot - 12), min(max(table["held"]), pivot + 24) + 1, 4):
                data = play_frame(args.root, c, witness, table, f)
                for _ in range(9 if f == pivot else 2 if f == pivot - 4 else 1):
                    proc.stdin.write(data)
        card = end_card(result)
        for _ in range(23):
            proc.stdin.write(card)
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")
