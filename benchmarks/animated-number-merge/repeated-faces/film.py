"""Overlay the original measured digit crops on the organizer's archived pictures."""

from collections import defaultdict
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
PAPER, INK, DIM, READ, REUSE = "#f7f4eb", "#192c29", "#53645d", "#a53322", "#007655"
SIZE = (1120, 670)


def text(d, x, y, value, size, bold=False, color=INK):
    face = FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")
    d.text((x, y), value, fill=color, font=ImageFont.truetype(str(face), size))


def read(file):
    return json.loads(file.read_bytes())


def logged(file):
    with gzip.open(file, "rt") as stream:
        return json.load(stream)


def sampled(src, packet):
    digest = packet["image"]
    data = (src / "pictures" / (digest + ".jpg")).read_bytes()
    assert sha256(data).hexdigest() == digest
    with Image.open(BytesIO(data)) as im:
        target = 512, round(512 * im.height / im.width)
        im.draft("RGB", target)
        return im.convert("RGB").resize(target, Image.Resampling.BILINEAR)


def rectangles(image, attempt):
    x, y, dx, dy, side = attempt["geometry"]
    i, wide = 0, False
    rects = []
    for width, height, digest, value, hit, last in attempt["faces"]:
        a, b = x + (i % 4) * dx, y + (i // 4) * dy
        margin = 0.49 if wide else 0.46
        box = tuple(
            round(v)
            for v in (
                a - side * margin,
                b - side * 0.42,
                a + side * margin,
                b + side * 0.42,
            )
        )
        face = image.crop(box)
        assert (
            face.size == (width, height)
            and sha256(face.tobytes()).hexdigest() == digest
        )
        rects.append((box, hit))
        if value is None and not wide:
            wide = True
        else:
            i += 1
            wide = False
    return rects


def frame_card(camera, packet, attempts, counts):
    im = sampled(camera, packet)
    page = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(page)
    text(d, 30, 14, "Which tiles need another read?", 39, True)
    text(
        d,
        32,
        70,
        "Red reads the digit. Green reuses a reading after checking that every pixel matches.",
        21,
        color=DIM,
    )
    for x, role, name in (
        (32, "previous", "Previous player"),
        (590, "trial", "Revised player"),
    ):
        text(d, x, 125, name, 27, True)
        picture = im.copy()
        overlay = ImageDraw.Draw(picture)
        for a in attempts[role]:
            for box, hit in rectangles(im, a):
                overlay.rectangle(
                    (box[0], box[1], box[2] - 1, box[3] - 1),
                    outline=REUSE if hit else READ,
                    width=2,
                )
        picture = picture.crop((90, 154, 423, 488)).resize(
            (371, 372), Image.Resampling.LANCZOS
        )
        page.paste(picture, (x, 175))
        new, hits = counts[role]
        text(d, x, 563, f"{new} digit reads", 28, True, READ)
        text(d, x, 603, f"{hits} reused", 23, True, REUSE)
    text(d, 918, 617, f"{packet['seconds']:.1f} s", 21, color=DIM)
    return page


def render(camera, panel, movie, receipt):
    s = read(panel / "result.json")
    roles = ("previous", "trial")
    packets = read(camera / "pictures.json")
    attempts = {}
    for role in roles:
        g = defaultdict(list)
        for r in logged(panel / (role + ".json.gz"))["boards"]:
            g[r["frame"]].append(r)
        attempts[role] = g
    selected = [r for r in packets if r["seconds"] <= 8.0]
    frames = []
    movie.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory() as temp:
        temp = Path(temp)
        listing = []

        def save(page, seconds):
            name = f"{len(listing) // 2}.png"
            page.save(temp / name)
            listing.extend([f"file '{name}'", f"duration {seconds:.2f}"])

        for p in selected:
            a = {role: attempts[role].get(p["frame"], []) for role in roles}
            counts = {}
            for role in roles:
                faces = [f for attempt in a[role] for f in attempt["faces"]]
                hits = sum(f[4] for f in faces)
                counts[role] = (len(faces) - hits, hits)
            save(frame_card(camera, p, a, counts), 1.6 if p == selected[0] else 0.2)
            frames.append(dict(frame=p["frame"], picture=p["image"], counts=counts))
        page = Image.new("RGB", SIZE, PAPER)
        d = ImageDraw.Draw(page)
        text(d, 32, 32, "The same 30-second game", 43, True)
        text(
            d,
            32,
            102,
            "Each version received the same original pictures and input receipts.",
            23,
            color=DIM,
        )
        for x, role, title in (
            (34, "previous", "Previous player"),
            (595, "trial", "Revised player"),
        ):
            a = s["checked"][role]
            text(d, x, 200, title, 29, True)
            text(
                d, x, 260, f"{a['audit']['recognitions']:,} digit reads", 37, True, READ
            )
            text(
                d,
                x,
                345,
                f"{s['medians'][role]['cpu_ms']:.0f} ms of player CPU",
                27,
                True,
            )
        host = "Ubuntu" if s["checked"]["trial"]["host"][0] == "Linux" else "Mac"
        text(
            d,
            34,
            485,
            f"All {len(packets)} decisions matched. CPU is the median of six replays on {host}.",
            23,
            color=DIM,
        )
        text(
            d,
            34,
            545,
            "The game still checks moving tiles and the last input on every turn.",
            22,
            color=DIM,
        )
        save(page, 4.7)
        listing.append(listing[-2])
        (temp / "frames.txt").write_text("\n".join(listing) + "\n")
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-loglevel",
                "error",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                "frames.txt",
                "-vf",
                "fps=25,format=yuv420p",
                "-c:v",
                "libx264",
                "-crf",
                "18",
                "-threads",
                "2",
                "-movflags",
                "+faststart",
                str(movie.resolve()),
            ],
            check=True,
            cwd=temp,
        )
    receipt.write_text(
        json.dumps(
            dict(frames=frames, sha256=sha256(movie.read_bytes()).hexdigest()), indent=2
        )
        + "\n"
    )


if __name__ == "__main__":
    render(*(Path(s).resolve() for s in sys.argv[1:]))
