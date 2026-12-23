"""Render the first different movement and ending from each registered game pair."""

from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from analyze import photo, read, steering, turns

FONTS = Path(__file__).resolve().parents[4] / "site/fonts"
TITLE = ImageFont.truetype(str(FONTS / "dm-sans-bold.ttf"), 33)
BODY = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 22)
SMALL = ImageFont.truetype(str(FONTS / "dm-sans.ttf"), 19)
BG, LIGHT, SUBTLE, GREEN = "#13212c", "#f4f5f2", "#c5d3d9", "#9ce2b9"
KEYS = {"a": "left", "d": "right", "w": "up", "s": "down"}


def side_by_side(root, course, candidate, frame, rows, label):
    canvas = Image.new("RGB", (1200, 680), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((24, 16), label, font=TITLE, fill=LIGHT)
    draw.text((1176, 24), f"{course.capitalize()} course   {frame / 20:.1f} s", font=SMALL, fill=SUBTLE, anchor="ra")
    variant = {"trial": "Wait and hold the waypoint", "waypoint": "Wait and update the waypoint",
               "loss": "Wait after a pictured reserve loss"}[candidate]
    for x, arm, title in ((24, "released", "Released player"), (612, candidate, variant)):
        row = rows[arm][frame]
        jpeg = photo(root / (course + "-" + arm) / "decision-pictures", row["image_sha256"])
        with Image.open(BytesIO(jpeg)) as camera:
            camera.thumbnail((564, 444), Image.Resampling.LANCZOS)
            canvas.paste(camera, (x + (564 - camera.width) // 2, 106 + (444 - camera.height) // 2))
        draw.text((x, 73), title, font=BODY, fill=LIGHT)
        keys = " + ".join(KEYS.get(key, key) for key in steering(row))
        draw.text((x, 565), "Steering    " + (keys or "none"), font=BODY, fill=GREEN)
        cash, ships = row.get("cash"), row.get("ships")
        if type(cash) is int and type(ships) is int:
            draw.text((x, 599), f"${cash:,}     {ships} ships", font=SMALL, fill=LIGHT)
    draw.text((24, 645), "Recorded game pictures at each decision, five per game second.", font=SMALL, fill=SUBTLE)
    return canvas.tobytes()


def scorecard(reports):
    canvas = Image.new("RGB", (1200, 680), BG)
    draw = ImageDraw.Draw(canvas)
    draw.text((44, 50), "Two minutes on each course", font=TITLE, fill=LIGHT)
    by_arm = {report["candidate"]: report for report in reports}
    by_arm["released"] = reports[0]
    if len(reports) == 1:
        columns = ((330, "released", "Released player"), (725, "loss", "Wait after reserve loss"))
    else:
        columns = ((222, "released", "Released"), (500, "trial", "Wait, hold waypoint"),
                   (842, "waypoint", "Wait, update waypoint"))
    for x, _, label in columns:
        draw.text((x, 155), label, font=BODY, fill=SUBTLE)
    for y, course in ((225, "stock"), (320, "fresh")):
        draw.text((44, y), course.capitalize(), font=TITLE, fill=LIGHT)
        for x, name, _ in columns:
            report = by_arm[name]
            run = report["runs"][course + "-" + name]
            cash, ships = run["sum_across_games"], run["end"]["ships"]
            value = (f"${cash:,}" if cash is not None else "Cash unreadable")
            value += f"  /  {ships} ships" if ships is not None else "  /  ships unreadable"
            draw.text((x, y), value, font=BODY, fill=LIGHT)
            restarts = run["confirmed_restarts"]
            restart_text = "1 restart" if restarts == 1 else f"{restarts} restarts"
            draw.text((x, y + 33), restart_text, font=SMALL, fill=SUBTLE)
    advancing = [label for report, (_, _, label) in zip(reports, columns[1:]) if report["advance"]]
    result = ", ".join(advancing) + " advances to a full flight" if advancing else "Keep the released player"
    draw.text((44, 465), result, font=TITLE, fill=GREEN)
    draw.text((44, 550), "A new game starts with eight ships. Cash is summed across the photographed games.", font=BODY, fill=SUBTLE)
    return canvas.tobytes()


def render(root, reports, output):
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1200x680", "-r", "5",
               "-i", "-", "-an", "-c:v", "libx264", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for report in reports:
            candidate = report["candidate"]
            for course in ("stock", "fresh"):
                rows = {name: {row["frame"]: row for row in turns(root / (course + "-" + name))}
                        for name in ("released", candidate)}
                shared = sorted(rows["released"].keys() & rows[candidate].keys())
                pivot = report["pairs"][course]["first_changed_control"]
                if pivot is None:
                    sequence = shared[-15:]
                else:
                    sequence = [f for f in shared if pivot - 24 <= f <= pivot + 48]
                for frame in sequence:
                    label = "First different control" if frame == pivot else "Asteroid Capitalist"
                    image = side_by_side(root, course, candidate, frame, rows, label)
                    for _ in range(6 if frame == pivot else 1):
                        encoder.stdin.write(image)
        card = scorecard(reports)
        for _ in range(22):
            encoder.stdin.write(card)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The comparison video failed to encode")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("reports", nargs="+", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.root.resolve(), [read(report) for report in args.reports], args.output.resolve())
