"""Render two original entrances, the later December junction, and the two best-score pictures."""

from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont, ImageOps

from bundles import HERE, restore

SECOND = HERE / "supply-shortage"
FONTS = next(p / "site/fonts" for p in HERE.parents if (p / "site/fonts").is_dir())
INK, PAPER, MUTED, BORDER = "#10252a", "#f4f0e6", "#bdcec9", "#476060"
GOLD, MINT = "#ffcb7e", "#92ecc7"
WIDTH, HEIGHT = 580, 348


@lru_cache(maxsize=16)
def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


def text(draw, x, y, words, size, color=PAPER, bold=False):
    draw.text((x, y), words, fill=color, font=font(size, bold), anchor="lt")


def clock(seconds):
    return f"{int(seconds) // 60}:{seconds % 60:04.1f}"


def enlarge(original, left, top, columns):
    w, h = original.size
    tile = min(w / 30, h / 22)
    x, y = (w - 30 * tile) / 2 + left * tile, (h - 20 * tile) / 2 + top * tile
    bounds = tuple(
        round(v) for v in (x, y, x + columns * tile, y + columns * 0.6 * tile)
    )
    return original.crop(bounds).resize((WIDTH, HEIGHT), Image.Resampling.LANCZOS)


def entrance(original, entry, accent):
    path = entry["path"]
    xs, ys = [cell % 30 for cell in path], [cell // 30 for cell in path]
    columns = 15
    left = max(0, min(30 - columns, (min(xs) + max(xs) + 1 - columns) / 2))
    top = max(0, min(20 - columns * 0.6, (min(ys) + max(ys) + 1 - columns * 0.6) / 2))
    panel = enlarge(original, left, top, columns)
    draw = ImageDraw.Draw(panel)
    pitch = WIDTH / columns
    for cell in path[1:-1]:
        x, y = (cell % 30 + 0.5 - left) * pitch, (cell // 30 + 0.5 - top) * pitch
        draw.ellipse((x - 3, y - 3, x + 3, y + 3), fill=accent, outline=INK)
    return panel


def read(path):
    return json.loads(path.read_bytes())


def make_scenes():
    report = read(SECOND / "results.json")
    screens = {}
    with tarfile.open(SECOND / "originals.tar.xz") as photos:
        for item in photos:
            with Image.open(BytesIO(photos.extractfile(item).read())) as im:
                screens[item.name[:-4]] = im.convert("RGB")
    entries = []
    for day, label, accent in [
        ("december", "December 11", GOLD),
        ("september", "September 14", MINT),
    ]:
        entry = report["entries"][day]
        entries.append(
            (
                label,
                clock(entry["seconds"]),
                entrance(screens[entry["picture"]], entry, accent),
                f"{entry['distance']} moves to the battery",
                f"{entry['battery']} charge",
            )
        )
    yield (
        90,
        "Eight charge. How far is the battery?",
        "Yellow is the player. Orange is a battery. The dots trace the shortest walk from the entrance.",
        entries,
        "Both attempts later ran out of charge. In September, the player started one move short.",
    )
    fork = report["fork"]
    for i in (1, 3, 4, 5):
        rows = fork["photos"][i]
        panels = []
        for role, label in [
            ("left_trial", "First trial"),
            ("shortage_trial", "Second trial"),
        ]:
            row = rows[role]
            key = row["key"].removeprefix("Arrow") if row["key"] != "skip" else "Wait"
            screen = enlarge(screens[row["picture"]], 7.5, 7.5, 10)
            panels.append(
                (label, clock(row["seconds"]), screen, key, f"{row['battery']} charge")
            )
        yield (
            48 if i == 1 else 18,
            "When should the player use its memory?",
            "December, floor eight. The first trial recalls a detour. The second follows its usual route.",
            panels,
            "Both have seen this room before. The second uses the detour only after a measured shortage.",
        )
    peaks = []
    with TemporaryDirectory() as name:
        for study, label in [(HERE, "First trial"), (SECOND, "Second trial")]:
            folder = Path(name) / label
            restore(study / "december.tar.xz", folder, HERE.parent / "december.tar.xz")
            peak = max(
                (
                    a["peak"]
                    for a in read(folder / "practice.json")["maze_attempts"]
                    if a["peak"]
                ),
                key=lambda p: p["score"],
            )
            with Image.open(folder / peak["image"]) as im:
                fitted = ImageOps.contain(
                    im.convert("RGB"), (WIDTH, HEIGHT), Image.Resampling.LANCZOS
                )
            pic = Image.new("RGB", (WIDTH, HEIGHT), INK)
            pic.paste(
                fitted, ((WIDTH - fitted.width) // 2, (HEIGHT - fitted.height) // 2)
            )
            peaks.append(
                (
                    label,
                    clock(peak["seconds"]),
                    pic,
                    f"{peak['score']:,} points",
                    f"Floor {peak['floor']}",
                )
            )
    yield (
        78,
        "The best score in ten minutes",
        "Each picture shows the best score reached in its own fresh December 11 practice game.",
        peaks,
        "Each player answered all 2,999 turns. The two complete games are in the replay gallery.",
    )


def render():
    film = HERE / "eight-charge.mp4"
    args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1280x720",
        "-r",
        "10",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-crf",
        "17",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(film),
    ]
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for idx, (frames, title, subtitle, panels, foot) in enumerate(make_scenes()):
            canvas = Image.new("RGB", (1280, 720), INK)
            draw = ImageDraw.Draw(canvas)
            text(draw, 40, 32, title, 45, bold=True)
            text(draw, 41, 102, subtitle, 23, MUTED)
            draw.line((40, 149, 1240, 149), fill=BORDER, width=2)
            for x, color, (name, when, picture, action, measure) in zip(
                (40, 660), (GOLD, MINT), panels
            ):
                text(draw, x, 172, name, 26, color, True)
                text(draw, x + 480, 178, when, 19, MUTED)
                canvas.paste(picture, (x, 217))
                draw.rectangle(
                    (x, 217, x + WIDTH, 217 + HEIGHT), outline=BORDER, width=2
                )
                text(draw, x, 586, action, 27, color, True)
                text(draw, x + 405, 591, measure, 22)
            draw.line((40, 635, 1240, 635), fill=BORDER, width=2)
            text(draw, 40, 660, foot, 22)
            if idx == 0:
                canvas.save(film.with_suffix(".jpg"), quality=93)
            frame = canvas.tobytes()
            for _ in range(frames):
                encoder.stdin.write(frame)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg could not write the comparison")


if __name__ == "__main__":
    render()
