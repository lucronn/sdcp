"""Render the same area of both original game cameras around the earlier turn."""

import argparse
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from film import BG, BODY, GREEN, KEYS, LIGHT, SMALL, SUBTLE, TITLE, photo, steering, turns


def picture(root, course, report, rows, frame, pivot):
    img = Image.new("RGB", (1200, 640), BG)
    draw = ImageDraw.Draw(img)
    course_name = "Stock course" if course == "stock" else "Second course"
    draw.text((24, 17), course_name, font=TITLE, fill=LIGHT)
    draw.text((1174, 24), f"{frame / 20:.1f} s", font=BODY, fill=SUBTLE, anchor="ra")
    for x, name, label in ((24, "released", "Released player"), (612, "turn", "One reversed turn")):
        draw.text((x, 77), label, font=BODY, fill=LIGHT)
        row = rows[name][frame]
        raw = photo(root / f"{course}-{name}" / "decision-pictures", row["image_sha256"])
        with Image.open(BytesIO(raw)) as camera:
            scale = camera.width / 200
            cx, cy = (round((value + .5) * scale) for value in report["visible_center"])
            left = max(0, min(camera.width - 740, cx - 370))
            top = max(0, min(camera.height - 490, cy - 245))
            crop = camera.crop((left, top, left + 740, top + 490))
            img.paste(crop.resize((564, 374), Image.Resampling.LANCZOS), (x, 121))
        keys = " + ".join(KEYS[key] for key in steering(row)) or "none"
        draw.text((x, 516), f"Steering   {keys}", font=BODY, fill=GREEN)
        ships = row.get("ships")
        if ships is not None:
            draw.text((x, 552), f"{ships} ships", font=BODY, fill=LIGHT)
    caption = "One movement is reversed here." if frame == pivot else "Both cameras show the same area of the course."
    draw.text((24, 601), caption, font=SMALL, fill=SUBTLE)
    return img.tobytes()


def result_card(results):
    img = Image.new("RGB", (1200, 640), BG)
    draw = ImageDraw.Draw(img)
    draw.text((40, 40), "When did the first ship disappear?", font=TITLE, fill=LIGHT)
    for x, label in ((350, "Released player"), (695, "One reversed turn")):
        draw.text((x, 140), label, font=BODY, fill=SUBTLE)
    for y, course, label in ((235, "stock", "Stock course"), (360, "fresh", "Second course")):
        draw.text((40, y), label, font=BODY, fill=LIGHT)
        for x, arm in ((350, "released"), (695, "turn")):
            s = results[course]["arms"][arm]
            loss = s["first_loss"]
            value = f"{loss['seconds']:.1f} seconds" if loss else f"Survived {s['game_s']:.0f} seconds"
            draw.text((x, y - 8), value, font=TITLE, fill=GREEN)
            draw.text((x, y + 38), f"${s['sum_across_games']:,} in two minutes", font=SMALL, fill=SUBTLE)
    draw.text((40, 531), "The earlier turns were picked from recorded losses.", font=BODY, fill=LIGHT)
    draw.text((40, 574), "The released notebook played all four games.", font=SMALL, fill=SUBTLE)
    return img.tobytes()


def render(root, results, output):
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1200x640",
           "-r", "5", "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for course in ("stock", "fresh"):
            rows = {arm: {r["frame"]: r for r in turns(root / f"{course}-{arm}")} for arm in ("released", "turn")}
            pivot = round(results[course]["intervention_s"] * 20)
            for frame in range(pivot - 12, pivot + 25, 4):
                data = picture(root, course, results[course], rows, frame, pivot)
                for _ in range(7 if frame in (pivot, pivot + 8) else 1):
                    encoder.stdin.write(data)
        card = result_card(results)
        for _ in range(23):
            encoder.stdin.write(card)
        encoder.stdin.close()
        if encoder.wait() != 0:
            raise RuntimeError("The film did not finish encoding")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("result", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.root, json.loads(args.result.read_bytes()), args.output)
