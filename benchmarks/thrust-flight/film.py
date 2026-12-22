"""Condense the matched organizer feeds and keep the pictured approach, crossing and clearance."""

import argparse
import json
import subprocess
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
BG = "#101d28"
WHITE = "#eff6f8"
MUTED = "#a9c2d2"
BLUE = "#80dcf6"
FONTS = HERE.parents[1] / "site/fonts"
SIZE = (1280, 740)
FPS = 12
NAMES = {"A": "September", "B": "October", "C": "November"}


@lru_cache(maxsize=18)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


class Camera:
    def __init__(self, folder):
        self.folder = folder
        packets = json.loads((folder / "pictures.json").read_bytes())
        self.photos = {round(t * 20): key for p in packets for t, key in p["recent"]}

    def show(self, key, box, size):
        with Image.open(self.folder / "pictures" / (key + ".jpg")) as pic:
            return (pic.crop(box) if box else pic).resize(
                size, Image.Resampling.LANCZOS
            )


def build(root, out):
    data = json.loads((HERE / "results.json").read_bytes())["courses"]
    args = [
        "ffmpeg",
        "-y",
        "-loglevel",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x740",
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
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(out),
    ]
    frames = 0
    cues = {}

    def base(title, subtitle):
        card = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(card)
        pen.text((28, 20), title, font=font(43, True), fill=WHITE)
        pen.text((30, 83), subtitle, font=font(23), fill=MUTED)
        return card

    with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:

        def send(card, count=1):
            nonlocal frames
            raw = card.tobytes()
            for _ in range(count):
                enc.stdin.write(raw)
            frames += count

        for case, month in NAMES.items():
            cues[case] = round(frames / FPS, 3)
            players = [
                (role, Camera(root / (case + "-" + role)), data[case][role])
                for role in ("previous", "lookahead")
            ]
            template = base(
                "Flying through the gaps",
                f"{month} course  /  Same seed and controls  /  5× game speed",
            )
            pen = ImageDraw.Draw(template)
            for x, label in [(30, "Previous notebook"), (653, "Looks one gate ahead")]:
                pen.text(
                    (x, 143),
                    label,
                    font=font(28, True),
                    fill=WHITE if x == 30 else BLUE,
                )
            for n in range(108):
                tick = min(896, max(1, round((n + 1) * 5 / FPS * 20)))
                card = template.copy()
                pen = ImageDraw.Draw(card)
                for (role, cam, score), x in zip(players, (30, 653), strict=True):
                    card.paste(cam.show(cam.photos[tick], None, (596, 447)), (x, 200))
                    events = [
                        e for e in score["passages"] if e["after"]["frame"] <= tick
                    ]
                    best = max(
                        (
                            sum(t["attempt"] == e["attempt"] for t in events)
                            for e in events
                        ),
                        default=0,
                    )
                    pen.text(
                        (x, 663),
                        f"Best flight so far   {best} "
                        + ("gate" if best == 1 else "gates"),
                        font=font(23, True),
                        fill=MUTED,
                    )
                pen.text(
                    (1250, 83),
                    f"{tick / 20:.1f} s",
                    font=font(24, True),
                    fill=WHITE,
                    anchor="ra",
                )
                send(card)

        cues["crossing"] = round(frames / FPS, 3)
        witnesses = [
            (case, rec) for case in NAMES for rec in data[case]["lookahead"]["passages"]
        ]
        if witnesses:
            case, rec = witnesses[0]
            cam = Camera(root / (case + "-lookahead"))
            card = base(
                "What counts as one gate?",
                f"{NAMES[case]} course  /  Three original camera frames from the trial",
            )
            pen = ImageDraw.Draw(card)
            for i, (name, label) in enumerate(
                (
                    ("before", "Approaching"),
                    ("inside", "Inside the gap"),
                    ("after", "Past the far edge"),
                )
            ):
                x = 28 + i * 415
                w = rec[name]
                y = round(w["plane"][1] * 2)
                top = max(0, min(600 - 280, y - 140))
                card.paste(
                    cam.show(w["picture"], (130, top, 510, top + 280), (390, 287)),
                    (x, 223),
                )
                pen.text((x, 530), label, font=font(25, True), fill=WHITE)
                pen.text(
                    (x, 574),
                    f"Game time   {w['frame'] / 20:.2f} s",
                    font=font(22),
                    fill=MUTED,
                )
            send(card, FPS * 5)
        cues["results"] = round(frames / FPS, 3)
        card = base(
            "Gates cleared in a single flight",
            "Each run lasted 45 game seconds. The printed points also rise between gates.",
        )
        pen = ImageDraw.Draw(card)
        for x, label in [
            (448, "Release"),
            (824, "Nearest gate only"),
            (1235, "Looks one gate ahead"),
        ]:
            pen.text((x, 183), label, font=font(25, True), fill=MUTED, anchor="ra")
        for i, (case, label) in enumerate(NAMES.items()):
            y = 264 + i * 91
            pen.text((30, y), label, font=font(32, True), fill=WHITE)
            for x, role in ((448, "previous"), (824, "trial"), (1235, "lookahead")):
                val = data[case].get(role)
                pen.text(
                    (x, y),
                    str(val["gates"]) if val else "—",
                    font=font(40, True),
                    fill=BLUE if role == "lookahead" else WHITE,
                    anchor="ra",
                )
        pen.text(
            (30, 614),
            "Sky Runner by Abolfazl Arzandi  /  External practice game on the public contest SDK",
            font=font(23),
            fill=MUTED,
        )
        send(card, FPS * 7)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Video encoding failed")
    return {"duration_s": frames / FPS, "cues": cues}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("--write", action="store_true")
    a = cli.parse_args()
    film = build(a.games, a.out)
    if a.write:
        (HERE / "film.json").write_text(json.dumps(film, indent=2) + "\n")
    else:
        assert json.loads((HERE / "film.json").read_bytes()) == film
    print(film)
