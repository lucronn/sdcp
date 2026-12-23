"""Show the first live clearance reversal on the original game cameras."""

from argparse import ArgumentParser
from io import BytesIO
import math
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film import BG, BODY, GREEN, KEYS, LIGHT, SMALL, SUBTLE, TITLE, photo, read, steering, turns


def camera(root, course, data, rows, frame):
    canvas = Image.new("RGB", (1200, 680), BG)
    draw = ImageDraw.Draw(canvas)
    pivot = data["first_control"]["turn"]
    draw.text((24, 18), f"First live reversal on course {course.upper()}", font=TITLE, fill=LIGHT)
    draw.text((1174, 27), f"{frame / 20:.1f} s", font=BODY, fill=SUBTLE, anchor="ra")
    for x, arm, label in ((24, "released", "Released player"), (612, "clearance", "Clearance trial")):
        row = rows[arm][frame]
        raw = photo(root / f"fresh-{course}-{arm}" / "decision-pictures", row["image_sha256"])
        with Image.open(BytesIO(raw)) as image:
            scale = image.width / 200
            cx, cy = (round((coord + 0.5) * scale) for coord in pivot["ship"])
            left = max(0, min(image.width - 696, cx - 348))
            top = max(0, min(image.height - 470, cy - 235))
            clip = image.crop((left, top, left + 696, top + 470)).resize((564, 381), Image.Resampling.LANCZOS)
        canvas.paste(clip, (x, 114))
        draw.text((x, 74), label, font=BODY, fill=LIGHT)
        keys = steering(row)
        draw.text((x, 515), " + ".join(KEYS[k] for k in keys) or "No movement", font=BODY, fill=GREEN)
        if type(row.get("ships")) is int:
            draw.text((x, 554), f"{row['ships']} ships", font=SMALL, fill=LIGHT)
        if frame == pivot["frame"]:
            sx, sy = x + (cx - left) * 564 / 696, 114 + (cy - top) * 381 / 470
            ux, uy = int("d" in keys) - int("a" in keys), int("s" in keys) - int("w" in keys)
            norm = math.hypot(ux, uy)
            ux, uy = ux / norm, uy / norm
            tip = (sx + ux * 54, sy + uy * 54)
            draw.line((sx + ux * 20, sy + uy * 20, *tip), fill=GREEN, width=4)
            draw.polygon(
                (
                    tip,
                    (tip[0] - ux * 12 - uy * 6, tip[1] - uy * 12 + ux * 6),
                    (tip[0] - ux * 12 + uy * 6, tip[1] - uy * 12 - ux * 6),
                ),
                fill=GREEN,
            )
    caption = (
        f"Space ahead fell from {pivot['previous_forward']:.0f} to {pivot['current_forward']:.0f} pixels. "
        f"The opposite direction had {pivot['current_reverse']:.0f} pixels clear."
    )
    draw.text((24, 612), caption, font=BODY, fill=LIGHT)
    draw.text((24, 648), "Distances measured in the 200-pixel-wide steering picture.", font=SMALL, fill=SUBTLE)
    return canvas.tobytes()


def end_card(result):
    canvas = Image.new("RGB", (1200, 680), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((38, 36), "Two minutes on each new course", font=TITLE, fill=LIGHT)
    for x, label in ((265, "Released player"), (711, "Clearance trial")):
        draw.text((x, 131), label, font=BODY, fill=SUBTLE)
    for y, course in ((222, "c"), (352, "d")):
        draw.text((38, y), f"Course {course.upper()}", font=BODY, fill=LIGHT)
        for x, arm in ((265, "released"), (711, "clearance")):
            s = result["courses"][course]["arms"][arm]
            draw.text((x, y - 8), f"${s['sum_across_games']:,}", font=TITLE, fill=GREEN)
            loss = s["first_loss"]
            first = f"First loss at {loss['seconds']:.1f} s" if loss else "No confirmed drop"
            draw.text((x, y + 39), first, font=BODY, fill=LIGHT)
            draw.text(
                (x, y + 72),
                f"{s['confirmed_restarts']} restarts  /  {s['end_ships']} ships left",
                font=SMALL,
                fill=SUBTLE,
            )
    verdict = "Advance to a longer trial" if result["advance"] else "Keep the released player"
    draw.text((38, 538), verdict, font=TITLE, fill=LIGHT)
    draw.text((38, 611), "Cash and ships are read from the game pictures.", font=SMALL, fill=SUBTLE)
    return canvas.tobytes()


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("results", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    result = read(args.results)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1200x680",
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for course, data in result["courses"].items():
            if not data["first_control"]:
                continue
            rows = {
                arm: {r["frame"]: r for r in turns(args.root / f"fresh-{course}-{arm}")}
                for arm in ("released", "clearance")
            }
            at = data["first_control"]["turn"]["frame"]
            for frame in range(max(4, at - 16), min(max(rows["released"]), at + 24) + 1, 4):
                pixels = camera(args.root, course, data, rows, frame)
                for _ in range(10 if frame == at else 1):
                    encoder.stdin.write(pixels)
        card = end_card(result)
        for _ in range(25):
            encoder.stdin.write(card)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("The game recording did not encode")
