"""Cut synchronized October camera pictures with the measured first choice and finish."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import Camera, font

SIZE = (1280, 760)
FPS = 20
BG, INK, SUB = "#13232b", "#f1f4ed", "#b6c8cc"
COLORS = ("#f3ce81", "#8ce3d5")
LEFT = (42, 668)
LABELS = ("Released pilot", "Field-center trial")
BOX = (132, 0, 668, 600)
PANEL = (465, 520)


def card(title, sub):
    image = Image.new("RGB", SIZE, BG)
    pen = ImageDraw.Draw(image)
    pen.text((40, 21), title, font=font(40, True), fill=INK)
    pen.text((42, 82), sub, font=font(23), fill=SUB)
    return image


def build(games, target):
    result = json.loads((HERE / "results.json").read_bytes())
    witness = json.loads((HERE / "targets.json").read_bytes())
    row = result["courses"]["B"]
    roles = ("released", "trial")
    cameras = {k: Camera(games / ("B-" + k)) for k in roles}
    counter = {role: {} for role in roles}
    for role in roles:
        attempts = {}
        events = {p["after"]["frame"]: p["attempt"] for p in row[role]["passages"]}
        for tick in range(1, 897):
            if tick in events:
                i = events[tick]
                attempts[i] = attempts.get(i, 0) + 1
            counter[role][tick] = max(attempts.values(), default=0)
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x760",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(target),
    ]
    cues = {}
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:

        def send(image, frames=1):
            nonlocal count
            data = image.tobytes()
            for _ in range(frames):
                encoder.stdin.write(data)
            count += frames

        def pictured(tick, speed, choice=False):
            title = (
                "One opening, two target heights"
                if choice
                else "Can the plane reach the sixth gate?"
            )
            subtitle = (
                f"First different control   /   Same picture   /   {tick / 20:.1f} seconds"
                if choice
                else f"October course   /   {speed}× speed   /   {tick / 20:.2f} game seconds"
            )
            image = card(title, subtitle)
            pen = ImageDraw.Draw(image)
            for x, role, label, color in zip(LEFT, roles, LABELS, COLORS, strict=True):
                camera = cameras[role]
                px, py = x + 35, 164
                pen.text((x, 122), label, font=font(27, True), fill=color)
                image.paste(camera.show(camera.photos[tick], BOX, PANEL), (px, py))
                if choice:
                    assert camera.photos[tick] == witness["picture"]
                    height = witness[role + "_target"]
                    l, r = witness["gate"][:2]
                    scale = 800 / witness["analysis_size"][0]
                    y = round(
                        py + (height * scale - BOX[1]) * PANEL[1] / (BOX[3] - BOX[1])
                    )
                    gx = round(
                        px
                        + ((l + r) * scale / 2 - BOX[0]) * PANEL[0] / (BOX[2] - BOX[0])
                    )
                    pen.line((gx - 25, y, gx + 25, y), fill=color, width=4)
                    message = f"Aim height   {round(height * scale)} px from top"
                else:
                    gates = counter[role][tick]
                    message = f"Best flight   {gates} " + (
                        "gate" if gates == 1 else "gates"
                    )
                pen.text((x + 34, 705), message, font=font(25, True), fill=INK)
            return image

        cues["october"] = count / FPS
        for tick in range(4, witness["frame"], 4):
            send(pictured(tick, 4))
        cues["choice"] = count / FPS
        send(pictured(witness["frame"], 1, True), FPS * 4)
        cues["approach"] = count / FPS
        last = row["before_first_loss"]["trial"]["frame"]
        for tick in range(witness["frame"], last + 1):
            send(pictured(tick, 1))
        cues["clearance"] = count / FPS
        image = card(
            "One frame before the trial crashed",
            f"Gate one    /    {last / 20:.2f} game seconds    /    Original picture scale",
        )
        pen = ImageDraw.Draw(image)
        for x, role, label, color in zip(LEFT, roles, LABELS, COLORS, strict=True):
            seen = row["before_first_loss"][role]
            camera = cameras[role]
            pen.text((x, 153), label, font=font(29, True), fill=color)
            box = (150, 205, 630, 595)
            px, py = x + 28, 233
            image.paste(camera.show(seen["picture"], box, (480, 390)), (px, py))
            cx, cy = seen["center"]
            right, rim = seen["edges"][1:3]
            mx = px + round(cx) - box[0] + 16
            y0, y1 = (py + round(y) - box[1] for y in (rim, cy))
            pen.line((px + right - box[0], y0, mx + 6, y0), fill=color, width=2)
            pen.line((mx, y0, mx, y1), fill=color, width=2)
            pen.line((mx - 6, y1, mx + 6, y1), fill=color, width=2)
            pen.text(
                (x + 28, 657),
                f"Center    {cy - rim:g} px below the rim",
                font=font(25, True),
                fill=INK,
            )
        send(image, FPS * 4)
        for tick in range(last + 1, last + 26):
            send(pictured(tick, 1))
        cues["finish"] = count / FPS
        for tick in range(last + 26, 897, 4):
            send(pictured(tick, 4))
        cues["results"] = count / FPS
        image = card(
            "Gates cleared in one flight",
            "Each gate needs pictures before, inside and past its far edge.",
        )
        pen = ImageDraw.Draw(image)
        for x, label, color in zip((510, 866), LABELS, COLORS, strict=True):
            pen.text((x, 186), label, font=font(26, True), fill=color)
        months = {
            "B": "October",
            "A": "September",
            "C": "November",
            "D": "December",
            "E": "January",
        }
        for i, (case, scores) in enumerate(result["courses"].items()):
            y = 254 + 72 * i
            pen.text((43, y), months[case], font=font(32, True), fill=INK)
            for x, role in zip((510, 866), roles):
                pen.text(
                    (x, y), str(scores[role]["gates"]), font=font(33, True), fill=INK
                )
        for y, title, values in (
            (
                352,
                "First Game Over",
                [f"{row[role]['endings'][0]['frame'] / 20:g} s" for role in roles],
            ),
            (
                450,
                "Printed score",
                [str(row[role]["peak_score"]["score"]) for role in roles],
            ),
        ):
            pen.text((43, y), title, font=font(29), fill=SUB)
            for x, value in zip((510, 866), values, strict=True):
                pen.text((x, y), value, font=font(30), fill=INK)
        pen.text(
            (43, 666),
            "Sky Runner by Abolfazl Arzandi  /  Public contest practice gateway",
            font=font(24),
            fill=SUB,
        )
        send(image, FPS * 4)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The flight movie could not be encoded")
    return dict(seconds=count / FPS, cues=cues)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    (HERE / "film.json").write_text(
        json.dumps(build(args.games, args.target), indent=2) + "\n"
    )
