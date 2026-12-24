"""Make the paired target, a fresh road and all eight fresh scorecards visible in one replay."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
HEALTH = HERE.parent
ROLES = ("release", "trial")
sys.path.insert(0, str(HEALTH / "two-crashes-on-606925"))
from original import read, unpack_archive

sys.path.insert(0, str(HEALTH / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 10
PANELS = (44, 660)


def canvas(title, detail):
    img = Image.new("RGB", (1280, 720), PAPER)
    draw = ImageDraw.Draw(img)
    text(draw, 43, 25, title, 41, INK, True)
    text(draw, 45, 98, detail, 23, MUTED)
    return img, draw


def shots(archives, work):
    measurements = read(HERE / "measurements.json")
    verdict = measurements["qualification"]
    manifests = read(HERE / "archives.json")
    courses = read(HERE / "courses.json")

    def selected(name):
        group = verdict["chosen"][name]
        return measurements["attempts"][group][name], manifests[group][name]

    def cameras(name):
        row, entry = selected(name)
        folder = work / name
        unpack_archive(entry, archives / entry["asset"], folder)
        return row, [Camera(folder / (name + "-" + r)) for r in ROLES]

    target, cams = cameras("width05")
    stamp = target["camera"]["first_different_request"]
    if not target["eligible"] or stamp is None:
        raise ValueError("The target cameras do not establish the pictured turn")
    event = target["events"]["trial"][0]
    pictured, = read(HEALTH / "two-crashes-on-606925/other-roads.json")["first_life_test"]["matches"]
    if pictured["image"] != event["image"] or pictured["box"] not in event["orange"]:
        raise ValueError("The marked corner does not match the live camera")
    side = event["side"].removeprefix("Arrow")
    old_end = target["release"]["crash_frames"][0]
    for tick in range(stamp - 12, old_end + 7):
        img, d = canvas(
            "The racer chose a longer turn",
            f"Practice road {target['seed']}   /   Race clock {tick / 20:.2f} s   /   Slow motion",
        )
        for x, cam, label, keys in zip(
            PANELS,
            cams,
            ("Current driver", "Camera rule"),
            ([side, "Down", "Down", "Down"], [side, side, "Down", "Down"]),
        ):
            text(d, x, 154, label, 28, INK, True)
            img.paste(cam.at(tick, 365), (x, 207))
            if tick == stamp:
                cx, cy = event["car"][:2]
                left, top, right, bottom = pictured["box"]
                bx = max(0, min(172, min(cx, left) - 23))
                by = max(0, min(172, min(cy, top) - 9))
                crop = cam.at(tick, 256).crop((bx, by, bx + 84, by + 84))
                mark = ImageDraw.Draw(crop)
                mark.rectangle((left - bx - 2, top - by - 2, right - bx + 2, bottom - by + 2),
                               outline="#fff1ad")
                mark.rectangle((cx - bx - 9, cy - by - 9, cx - bx + 9, cy - by + 9),
                               outline="#e4f8fb")
                crop = crop.resize((168, 168), Image.Resampling.NEAREST)
                img.paste(crop, (x + 387, 207))
                text(d, x + 387, 390, "Orange corner", 19, MUTED)
                text(d, x + 387, 417, "Car below", 19, MUTED)
            text(
                d,
                x,
                592,
                "   ".join(keys),
                26,
                GREEN if label == "Camera rule" else INK,
                True,
            )
        text(
            d,
            45,
            658,
            f"Keys requested at {stamp / 20:.2f} seconds. Each lasts 50 ms.",
            23,
            MUTED,
        )
        yield img, 32 if tick == stamp else 2
    img, d = canvas(
        "First life on the same road",
        "Each camera stops at its own first crash or finish.",
    )
    for x, cam, role, label in zip(
        PANELS, cams, ROLES, ("Current driver", "Camera rule")
    ):
        row = target[role]
        frame, points = (
            (row["crash_frames"][0], row["cards"][0])
            if row["cards"]
            else (2400, row["final"])
        )
        text(d, x, 153, label, 28, INK, True)
        img.paste(cam.at(min(frame, max(cam.frames)), 362), (x, 207))
        text(d, x, 595, f"{points} points   /   {frame / 20:.2f} s", 30, GREEN, True)
        text(
            d,
            x,
            654,
            f"{len(row['crash_frames'])} crash"
            + ("" if len(row["crash_frames"]) == 1 else "es")
            + " over two minutes",
            23,
            MUTED,
        )
    yield img, 40
    fresh = [name for name in courses["unseen"] if selected(name)[0]["eligible"]]
    example = next(iter(verdict["fresh_changed"]), None)
    if example is None:
        example = max(
            fresh, key=lambda name: len(selected(name)[0]["release"]["crash_frames"])
        )
    row, cams = cameras(example)
    first = row["camera"]["first_different_request"]
    crashes = row["release"]["crash_frames"]
    start = (crashes[0] - 23) if crashes else 230
    if first is not None:
        start = first - 8
    for tick in range(start, start + 35):
        img, d = canvas(
            f"Fresh road {row['seed']}",
            f"Both notebooks get two minutes   /   Race clock {tick / 20:.2f} s",
        )
        for x, cam, role, label in zip(
            PANELS, cams, ROLES, ("Current driver", "Camera rule")
        ):
            text(d, x, 152, label, 28, INK, True)
            img.paste(cam.at(tick, 365), (x, 207))
            n = len(row[role]["crash_frames"])
            text(d, x, 594, f"{row[role]['best']} points   /   {n} crashes", 30, GREEN, True)
        caption = (
            f"First different request at {first / 20:.2f} s."
            if first is not None
            else f"All {row['release']['controls']} requests and {row['release']['pictures']:,} pictures matched."
            if row["eligible"]
            else "This pair did not complete a comparable decision clock."
        )
        text(d, 45, 658, caption, 23, MUTED)
        yield img, 2
    if example == "corner2" and first is None:
        repeated = read(HERE / "repeated-approach.json")
        assert repeated["crash_frames"] == crashes and len(set(repeated["spacing_frames"])) == 1
        for offset in range(-20, 5):
            img, d = canvas("Five crashes, each worth 114 points",
                            f"The last {repeated['request_suffix_decisions']} steering decisions repeated before every crash.")
            for x, end, label in zip(PANELS, (crashes[0], crashes[-1]), ("First crash", "Fifth crash")):
                tick = end + offset
                text(d, x, 152, label, 28, INK, True)
                img.paste(cams[0].at(tick, 365), (x, 207))
                text(d, x, 594, f"Race clock {tick / 20:.2f} s", 30, GREEN, True)
            gap = repeated["spacing_frames"][0] / repeated["fps"]
            text(d, 45, 658, f"Crashes were {gap:.1f} seconds apart. The right turn was due one tick after impact.", 23, MUTED)
            yield img, 18 if offset == 0 else 2
    img, d = canvas(
        "Eight fresh practice roads",
        "Best score in one life and crashes per two-minute race",
    )
    for x, label in ((53, "Road"), (450, "Current driver"), (795, "Camera rule")):
        text(d, x, 161, label, 26, MUTED, True)
    for i, name in enumerate(courses["unseen"]):
        row, _ = selected(name)
        y = 220 + i * 51
        road_label = str(row["seed"]) if row["eligible"] else f"{row['seed']} (incomplete)"
        text(d, 53, y, road_label, 27, INK)
        for x, role in zip((450, 795), ROLES):
            crashes = len(row[role]["crash_frames"])
            text(d, x, y, f"{row[role]['best']}  /  {crashes}", 27, INK, True)
    text(
        d,
        53,
        660,
        f"{len(fresh)} comparable roads   /   {len(verdict['fresh_changed'])} with a different move   /   {len(verdict['fresh_improved'])} improved",
        23,
        GREEN,
        True,
    )
    yield img, 64


def encode(output, frames):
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
        "1280x720",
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
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        output,
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for frame, hold in frames:
            raw = frame.tobytes()
            for _ in range(hold):
                encoder.stdin.write(raw)
        encoder.stdin.close()
        if encoder.wait():
            raise ValueError("Replay encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("archives", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    with TemporaryDirectory() as tmp:
        encode(args.output, shots(args.archives.resolve(), Path(tmp)))
