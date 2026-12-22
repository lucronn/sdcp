"""Show the same photographed error in both readers, then their two separate live games."""

from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageChops, ImageDraw, ImageStat

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from film import BG, BLUE, WHITE, MUTED, Camera, font

ROLES = ("released", "trial")
PANELS = (32, 652)
SIZE = (596, 420)
Y = 153
FRAME_SIZE = (1280, 684)
CROP = (160, 235, 678, 600)
FPS = 20


def card(title, subtitle):
    pic = Image.new("RGB", FRAME_SIZE, BG)
    pen = ImageDraw.Draw(pic)
    pen.text((32, 14), title, font=font(37, True), fill=WHITE)
    pen.text((32, 71), subtitle, font=font(22), fill=MUTED)
    return pic


def make(games, path):
    audit = json.loads((HERE / "archived-readings.json").read_bytes())
    scores = json.loads((HERE / "results.json").read_bytes())
    example = next(v for v in audit["courses"]["B"]["examples"] if v["frame"] == 204)
    camera = Camera(games / "B-released")
    assert camera.photos[204] == example["jpeg"]
    samples = []
    chapters = []
    count = 0
    args = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-s",
        "1280x684",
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
        str(path),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:

        def send(pic):
            nonlocal count
            enc.stdin.write(pic.tobytes())
            count += 1

        chapters.append({"title": "The tracking error", "seconds": 0})
        for idx in range(120):
            frame = min(164 + idx, 204)
            frozen = frame == 204
            pic = card(
                "What the flight reader called a plane",
                "Both panels show the same October picture. The box marks the reader’s answer."
                if frozen
                else "October practice flight. Both readers see the same incoming gate.",
            )
            p = ImageDraw.Draw(pic)
            crop = camera.show(camera.photos[frame], CROP, SIZE)
            for x, role, label, color in zip(
                PANELS,
                ROLES,
                ("Released reader", "Trial reader"),
                ("#ffac76", BLUE),
                strict=True,
            ):
                pic.paste(crop, (x, Y))
                p.text((x, 108), label, font=font(26, True), fill=color)
                if frozen:
                    l, t, r, b = example[role]["box"]
                    corners = [
                        x + (l - CROP[0]) * SIZE[0] / (CROP[2] - CROP[0]),
                        Y + (t - CROP[1]) * SIZE[1] / (CROP[3] - CROP[1]),
                        x + (r - CROP[0]) * SIZE[0] / (CROP[2] - CROP[0]),
                        Y + (b - CROP[1]) * SIZE[1] / (CROP[3] - CROP[1]),
                    ]
                    p.rectangle(corners, outline=color, width=4)
                    p.text(
                        (x, 605),
                        f"{example[role]['error_px']:g} px from the plane",
                        font=font(28, True),
                        fill=color,
                    )
                else:
                    p.text(
                        (x, 605),
                        f"{frame / 20:.2f} game seconds",
                        font=font(23),
                        fill=MUTED,
                    )
            if idx in (0, 80):
                samples.append((count, [crop, crop]))
            send(pic)
        for case, month in (("B", "October"), ("E", "February")):
            chapter = {"title": month + " live flights", "seconds": count / FPS}
            row = scores["cases"][case]
            cams = [Camera(games / (case + "-" + role)) for role in ROLES]
            sides = [row["sides"][role] for role in ROLES]
            losses = [s["first_crash_frame"] for s in sides if s["first_crash_frame"]]
            end = min(896, min(losses) + 12) if losses else 896
            chapter.update(first_frame=end - 119, last_frame=end)
            chapters.append(chapter)
            for i in range(120):
                f = end - 119 + i
                pic = card(
                    month + "  /  Two live flights",
                    "Same course and game clock. Each player has 45 seconds.",
                )
                p = ImageDraw.Draw(pic)
                originals = []
                for x, cam, side, label in zip(
                    PANELS, cams, sides, ("Released pilot", "Trial pilot"), strict=True
                ):
                    # Use a 4:3 window for the uncut 800 x 600 game feed.
                    im = cam.show(cam.photos[f], None, (560, 420))
                    originals.append(im)
                    pic.paste(im, (x, Y))
                    p.text((x, 108), label, font=font(26, True), fill=WHITE)
                    gates = sum(
                        v["attempt"] == 1 and v["after"]["frame"] <= f
                        for v in side["passages"]
                    )
                    p.text(
                        (x, 593),
                        f"{f / 20:.2f} s   ·   First flight: {gates} gates cleared",
                        font=font(23),
                        fill=BLUE,
                    )
                if i in (0, 100):
                    samples.append((count, originals))
                send(pic)
        chapters.append({"title": "First-flight result", "seconds": count / FPS})
        pic = card(
            "How far each pilot flew",
            "Gates cleared before the first crash or the 45-second limit.",
        )
        p = ImageDraw.Draw(pic)
        for x, role, label in zip(
            PANELS, ROLES, ("Released pilot", "Trial pilot"), strict=True
        ):
            p.text((x, 150), label, font=font(30, True), fill=BLUE)
            for y, case, month in [(233, "B", "October"), (311, "E", "February")]:
                v = scores["cases"][case]["sides"][role]["first_life_gates"]
                p.text((x, y), f"{month}     {v} gates", font=font(35), fill=WHITE)
        total = audit["totals"]["trial"]
        p.text(
            (32, 485),
            f"The trial located the plane on {total['correct']} of {sum(total.values())} scorable archived pictures.",
            font=font(25),
            fill=WHITE,
        )
        p.text(
            (32, 546),
            "Sky Runner  ·  Public contest practice gateway",
            font=font(21),
            fill=MUTED,
        )
        for _ in range(65):
            send(pic)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg failed to encode the comparison")
    probe = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", path]
        )
    )["streams"][0]
    assert (
        int(probe["nb_frames"]),
        probe["width"],
        probe["height"],
        probe["avg_frame_rate"],
    ) == (count, *FRAME_SIZE, "20/1")
    for tick, originals in samples:
        png = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(tick / FPS),
                "-i",
                path,
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-",
            ]
        )
        with Image.open(BytesIO(png)) as decoded:
            for x, original in zip(PANELS, originals, strict=True):
                got = decoded.crop(
                    (x, Y, x + original.width, Y + original.height)
                ).convert("RGB")
                assert (
                    max(ImageStat.Stat(ImageChops.difference(got, original)).mean) < 8
                )
    return dict(
        chapters=chapters,
        frames=count,
        seconds=count / FPS,
        size=FRAME_SIZE,
        decoded_samples=[t for t, _ in samples],
        sha256=sha256(path.read_bytes()).hexdigest(),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    print(json.dumps(make(args.games, args.output), indent=2))
