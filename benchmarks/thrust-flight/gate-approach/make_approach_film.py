"""Render real side-by-side flights and pause on the last picture before the first October crash."""

import json
from hashlib import sha256
from io import BytesIO
import subprocess
import sys
from PIL import Image, ImageDraw, ImageChops, ImageStat

from compare_approach import HERE, picture_at

sys.path.insert(0, str(HERE.parent))
from film import Camera, BG, MUTED, WHITE, BLUE, font

PANELS = (32, 656)
Y = 148
FPS = 20
SIZE = (1280, 680)
GAME = (560, 420)
ROLES = ("released", "trial")


def clearance(w):
    if w["game_over"]:
        return "Game Over"
    if not w["center"] or not w["edges"]:
        return "No clear view of both rims"
    y = w["center"][1]
    top, bottom = w["edges"][2:]
    if y < top:
        return f"Center {top - y:g} px above the opening"
    if y > bottom:
        return f"Center {y - bottom:g} px below the opening"
    return f"Center inside the opening by {min(y - top, bottom - y):g} px"


def make(games, film):
    data = json.loads((HERE / "results.json").read_bytes())["cases"]
    frames = 0
    seen = []
    chapters = []
    sample = []
    args = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x680",
        "-r",
        "20",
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
        str(film),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as enc:

        def send(pic):
            nonlocal frames
            enc.stdin.write(pic.tobytes())
            frames += 1

        def section(name):
            chapters.append({"title": name, "seconds": frames / FPS})

        def base(title, caption):
            out = Image.new("RGB", SIZE, BG)
            p = ImageDraw.Draw(out)
            p.text((32, 12), title, font=font(37, True), fill=WHITE)
            p.text((32, 67), caption, font=font(23), fill=MUTED)
            return out

        def clip(case, title, caption, ticks, freeze=False):
            section(title)
            folders = [games / (case + "-" + role) for role in ROLES]
            cams = [Camera(f) for f in folders]
            sides = [data[case]["sides"][role] for role in ROLES]
            meters = (
                [clearance(picture_at(f, ticks[0])) for f in folders]
                if freeze
                else None
            )
            for j, tick in enumerate(ticks):
                plate = base(title, caption)
                p = ImageDraw.Draw(plate)
                originals = []
                for i, (x, cam, side, label) in enumerate(
                    zip(PANELS, cams, sides, ("Released pilot", "Steering trial"))
                ):
                    im = cam.show(cam.photos[tick], None, GAME)
                    originals.append(im)
                    plate.paste(im, (x, Y))
                    p.text((x, 105), label, font=font(26, True), fill=WHITE)
                    gates = sum(
                        v["attempt"] == 1 and v["after"]["frame"] <= tick
                        for v in side["passages"]
                    )
                    p.text(
                        (x, 582),
                        f"{tick / 20:.2f} s    ·    First flight: {gates} gates",
                        font=font(23),
                        fill=BLUE,
                    )
                    if meters:
                        p.text((x, 625), meters[i], font=font(22, True), fill=WHITE)
                if j == len(ticks) // 2:
                    sample.append((frames, originals))
                    seen.append(
                        {
                            "film_frame": frames,
                            "game_frame": tick,
                            "pictures": [c.photos[tick] for c in cams],
                        }
                    )
                send(plate)

        crash = min(
            s["first_crash_frame"]
            for s in data["B"]["sides"].values()
            if s["first_crash_frame"]
        )
        # October’s historical sixth-gate collision is also this pair’s upper bound.
        last = crash - 1
        clip(
            "B",
            "October  /  The approach",
            "Two separate games on the same course.",
            list(range(max(1, last - 119), last + 1)),
        )
        clip(
            "B",
            "One picture before impact",
            "Each distance comes from the pictured fuselage and pillar.",
            [last] * 40,
            True,
        )
        clip(
            "B",
            "October  /  Through the opening",
            "First-flight gates require an approach, passage and clearance on camera.",
            list(range(crash, min(crash + 80, 897))),
        )
        finish = min(
            [
                s["first_crash_frame"] + 14
                for s in data["E"]["sides"].values()
                if s["first_crash_frame"]
            ]
            + [896]
        )
        clip(
            "E",
            "March  /  A new course",
            "The trial flew first. Both pilots had the same 45-second limit.",
            list(range(max(1, finish - 99), finish + 1)),
        )
        section("Results")
        card = base(
            "Gates cleared on the first flight",
            "Every flight was scored from its original camera feed.",
        )
        p = ImageDraw.Draw(card)
        for x, role, label in zip(PANELS, ROLES, ("Released pilot", "Steering trial")):
            p.text((x, 153), label, font=font(28, True), fill=BLUE)
            for yy, case, month in ((235, "B", "October"), (320, "E", "March")):
                score = data[case]["sides"][role]["first_life_gates"]
                p.text((x, yy), f"{month}    {score} gates", font=font(35), fill=WHITE)
        p.text(
            (32, 521),
            "Sky Runner   ·   Public contest practice gateway",
            font=font(23),
            fill=MUTED,
        )
        for _ in range(60):
            send(card)
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("Flight film encoding failed")
    stream = json.loads(
        subprocess.check_output(
            ["ffprobe", "-v", "error", "-show_streams", "-of", "json", film]
        )
    )["streams"][0]
    assert (
        int(stream["nb_frames"]),
        stream["width"],
        stream["height"],
        stream["avg_frame_rate"],
    ) == (frames, *SIZE, "20/1")
    for tick, pics in sample:
        png = subprocess.check_output(
            [
                "ffmpeg",
                "-v",
                "error",
                "-ss",
                str(tick / FPS),
                "-i",
                film,
                "-frames:v",
                "1",
                "-f",
                "image2pipe",
                "-vcodec",
                "png",
                "-",
            ]
        )
        with Image.open(BytesIO(png)) as actual:
            for x, im in zip(PANELS, pics):
                got = actual.crop((x, Y, x + im.width, Y + im.height)).convert("RGB")
                assert max(ImageStat.Stat(ImageChops.difference(got, im)).mean) < 8
    return {
        "chapters": chapters,
        "decoded_samples": seen,
        "seconds": frames / FPS,
        "size": SIZE,
        "frames": frames,
        "sha256": sha256(film.read_bytes()).hexdigest(),
    }
