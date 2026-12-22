"""Render synchronized original pictures and the separately verified gate count."""

import argparse
import json
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import Camera, font

FPS = 20
SIZE = (1280, 784)
BG, INK, MUTED, ACCENT = "#101b28", "#faf6ee", "#b7cad8", "#83e6d5"
MONTH = {"A": "September", "B": "October", "C": "November"}
PANELS = (49, 671)


def canvas(title, sub):
    image = Image.new("RGB", SIZE, BG)
    draw = ImageDraw.Draw(image)
    draw.text((49, 22), title, font=font(43, True), fill=INK)
    draw.text((51, 85), sub, font=font(23), fill=MUTED)
    return image


def build(originals, trials, results, output):
    courses = results["courses"]
    command = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x784",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "20",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    count = 0
    cues = {}
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:

        def send(image, frames=1):
            nonlocal count
            data = image.tobytes()
            for _ in range(frames):
                encoder.stdin.write(data)
            count += frames

        def segment(case, frames, speed):
            row = courses[case]
            cameras = [
                Camera(originals / (case + "-lookahead")),
                Camera(trials / (case + "-earlier")),
            ]
            base = canvas(
                "Letting go of the climb key sooner",
                f"{MONTH[case]} course     /     Same starting conditions     /     {speed}× game speed",
            )
            labels = ImageDraw.Draw(base)
            for x, title, color in zip(
                PANELS,
                ("Current pilot", "Releases thrust earlier"),
                (INK, ACCENT),
                strict=True,
            ):
                labels.text((x, 142), title, font=font(29, True), fill=color)
            for tick in frames:
                image = base.copy()
                pen = ImageDraw.Draw(image)
                pen.text(
                    (1228, 86),
                    f"Game clock   {tick / 20:.2f} s",
                    font=font(23, True),
                    fill=INK,
                    anchor="ra",
                )
                for x, role, camera in zip(
                    PANELS, ("released", "earlier"), cameras, strict=True
                ):
                    view = camera.show(
                        camera.photos[tick], (112, 0, 688, 600), (505, 526)
                    )
                    image.paste(view, (x + 27, 194))
                    passed = [
                        w for w in row[role]["passages"] if w["after"]["frame"] <= tick
                    ]
                    best = max(
                        (
                            sum(v["attempt"] == w["attempt"] for v in passed)
                            for w in passed
                        ),
                        default=0,
                    )
                    pen.text(
                        (x + 27, 733),
                        f"{best} {'gate' if best == 1 else 'gates'} cleared",
                        font=font(25, True),
                        fill=INK,
                    )
                if (
                    case == "B"
                    and tick == courses["B"]["released"]["endings"][0]["frame"]
                ):
                    cues["october_crash"] = count / FPS
                send(image)

        segment("B", range(4, 480, 4), 4)
        cues["october_approach"] = count / FPS
        segment("B", range(480, 661), 1)
        cues["last_picture"] = count / FPS
        last = courses["B"]["last_approach"]
        card = canvas(
            "One frame before impact",
            "October at 31.15 game seconds. The marks show the plane’s center and the top edge of the opening.",
        )
        pen = ImageDraw.Draw(card)
        for x, role, label, folder in zip(
            PANELS,
            ("released", "earlier"),
            ("Current pilot", "Releases thrust earlier"),
            (originals / "B-lookahead", trials / "B-earlier"),
            strict=True,
        ):
            seen = last[role]
            camera = Camera(folder)
            # Keep the original pixel scale so the pictured distance matches the caption.
            view = camera.show(seen["picture"], (155, 185, 635, 590), (480, 405))
            left, top = x + 32, 228
            card.paste(view, (left, top))
            pen.text((x, 148), label, font=font(30, True), fill=INK)
            cx, cy = seen["center"]
            edge = left + cx - 155 - 20
            high = top + cy - 185
            low = top + seen["upper_rim_y"] - 185
            pen.line((edge, high, edge, low), fill=ACCENT, width=3)
            pen.line((edge - 6, high, edge + 11, high), fill=ACCENT, width=3)
            pen.line(
                (edge - 6, low, left + seen["gate_left"] - 155, low),
                fill=ACCENT,
                width=3,
            )
            pen.text(
                (x + 32, 664),
                f"Center was {seen['pixels_above_opening']:g} px above the gap",
                font=font(28, True),
                fill=ACCENT,
            )
        send(card, FPS * 5)
        for case in ("A", "C"):
            cues[MONTH[case].lower()] = count / FPS
            # Show the two controls at the same game time surrounding the first loss,
            # or the last five seconds when neither flight has a loss.
            losses = [
                e["frame"]
                for role in ("released", "earlier")
                for e in courses[case][role]["endings"]
            ]
            end = min(896, min(losses) + 22) if losses else 896
            segment(case, range(max(1, end - 100), end + 1), 1)
        cues["results"] = count / FPS
        card = canvas(
            "Gates cleared in one flight",
            "Three matched 45-second courses. Each gate has a picture before, inside and after the opening.",
        )
        pen = ImageDraw.Draw(card)
        for x, title in ((735, "Current pilot"), (1218, "Releases thrust earlier")):
            pen.text((x, 201), title, font=font(29, True), fill=MUTED, anchor="ra")
        for i, case in enumerate(("A", "B", "C")):
            y = 288 + i * 105
            pen.text((60, y), MONTH[case], font=font(39, True), fill=INK)
            for x, role, color in ((735, "released", INK), (1218, "earlier", ACCENT)):
                pen.text(
                    (x, y - 4),
                    str(courses[case][role]["gates"]),
                    font=font(52, True),
                    fill=color,
                    anchor="ra",
                )
        pen.text(
            (60, 691),
            "Sky Runner by Abolfazl Arzandi  /  External game running on the public contest practice SDK",
            font=font(24),
            fill=MUTED,
        )
        send(card, FPS * 6)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode replay")
    return {"duration_s": count / FPS, "cues": cues}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("originals", "trials", "output"):
        parser.add_argument(name, type=Path)
    args = parser.parse_args()
    meta = build(
        args.originals,
        args.trials,
        json.loads((HERE / "results.json").read_bytes()),
        args.output,
    )
    (args.output.parent / "film.json").write_text(json.dumps(meta, indent=2) + "\n")
