"""Compare the half-health pilot with the actual cameras from the unconditional cap trial."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
CAP = HERE.parent / "cap-stripe-time"
sys.path.insert(0, str(HERE.parent / "after-result-card"))
from replay import ACCENT, BG, Camera, FPS, MUTED, TEXT, font


def read(path):
    return json.loads(path.read_bytes())


def label(draw, x, y, s, pt, *, color=TEXT, strong=False):
    draw.text((x, y), s, font=font(pt, strong), fill=color)


def shot(
    seed,
    cameras,
    tick,
    explanation,
    captions,
    titles,
):
    image = Image.new("RGB", (960, 620), BG)
    draw = ImageDraw.Draw(image)
    label(draw, 28, 15, f"Off Line   /   Road {seed}", 31, strong=True)
    label(draw, 824, 22, f"{tick / 20:.2f} s", 21, color=MUTED)
    label(draw, 28, 66, explanation, 20, color=MUTED)
    for x, camera, title, caption in zip((28, 510), cameras, titles, captions, strict=True):
        label(draw, x, 111, title, 24, strong=True)
        image.paste(camera.image(tick), (x, 156))
        label(draw, x, 564, caption, 22, color=ACCENT, strong=True)
    return image


def later_split(root, row):
    name = "confirm11"
    folder = root / ("repeat" if "original_clock" in row else "roads")
    cameras = [Camera(folder, name, role, row[role]) for role in ("release", "trial")]
    titles = ("Contest download", "Uses pictured health")
    event = row["steering"]["over_budget"][0]
    tick = event["frame"]
    assert tick == row["first_different_control"] and event["picture"] == cameras[1].hashes[tick]
    assert all(cameras[0].hashes[k] == cameras[1].hashes[k] for k in range(1, tick + 1))
    health = round(100 * event["pictured_car"]["health_fill"])
    first = shot(
        row["seed"],
        cameras,
        tick,
        f"The current driver and the pilot first steer differently here. Health is {health}%.",
        ("Took the wider turn", "Stayed on the stripe"),
        titles,
    )
    for _ in range(36):
        yield first
    second_crash = cameras[1].crashes[1]
    assert tick < second_crash and len(cameras[0].crashes) == 1
    for frame in range(tick + 2, second_crash, 4):
        yield shot(
            row["seed"],
            cameras,
            frame,
            "From the first different turn to the next crash.",
            ("", ""),
            titles,
        )
    scores = [row[role]["best_life"] for role in ("release", "trial")]
    after = shot(
        row["seed"],
        cameras,
        second_crash,
        "The pilot crashes again. The contest download finishes this life.",
        (f"Best life: {scores[0]}", f"Best life: {scores[1]}"),
        titles,
    )
    for _ in range(36):
        yield after


def render(older, root):
    cap_rows = read(CAP / "results.json")["controls"]["roads"]
    result = read(HERE / "results.json")
    # The comparison table uses three drivers recorded across two experiments.
    # Check that the selected driver reproduced its score on all four shared roads.
    for name, row in result["roads"].items():
        for key in ("layout", "best_life", "crashes"):
            assert cap_rows[name]["release"][key] == row["release"][key]
    for name in ("height1", "confirm11"):
        rows = [cap_rows[name], result["roads"][name]]
        cameras = [
            Camera(base / ("repeat" if "original_clock" in row else "roads"), name, "trial", row["trial"])
            for base, row in zip((older, root), rows, strict=True)
        ]
        event = rows[0]["steering"]["over_budget"][0]
        tick = event["frame"]
        matches = [
            e
            for key in ("over_budget", "kept_at_low_health")
            for e in rows[1]["steering"][key]
            if e["frame"] == tick
        ]
        (newer,) = matches
        assert all(
            event[k] == newer[k] for k in ("picture", "ordinary", "wider", "stripe_ticks", "pictured_car")
        )
        assert all(camera.hashes[tick] == event["picture"] for camera in cameras)
        assert cameras[0].hashes.keys() == cameras[1].hashes.keys() and all(
            cameras[0].hashes[k] == cameras[1].hashes[k] for k in range(1, tick + 1)
        )
        left_result = rows[0]["trial"]
        left_widened = event["took_wide"]
        left_title = "Always cap stripe time"
        if name == "height1":
            pair = rows[1]
            assert tick == pair["first_different_control"] and newer["parent_would_widen"]
            folder = root / ("repeat" if "original_clock" in pair else "roads")
            left_result = pair["release"]
            cameras[0] = Camera(folder, name, "release", left_result)
            assert all(cameras[0].hashes[k] == cameras[1].hashes[k] for k in range(1, tick + 1))
            left_widened = True
            left_title = "Contest download"
        titles = (left_title, "Uses pictured health")
        seed = rows[1]["seed"]
        for frame in range(tick - 38, tick, 2):
            yield shot(
                seed,
                cameras,
                frame,
                "The two recorded cars have seen the same road so far.",
                ("", ""),
                titles,
            )
        health = round(100 * newer["pictured_car"]["health_fill"])
        stay, wide = event["stripe_ticks"]
        caption = (
            f"Car health is {health}%. Going wider costs {stay - wide} of the next four scoring ticks."
        )
        choices = [
            "Took the wider turn" if widened else "Stayed on the stripe"
            for widened in (left_widened, newer["took_wide"])
        ]
        decision = shot(seed, cameras, tick, caption, choices, titles)
        for _ in range(31):
            yield decision
        for frame in range(tick + 2, tick + 62, 2):
            crashes = [bisect_right(c.crashes, frame) for c in cameras]
            counters = [f"{n} crash" + ("" if n == 1 else "es") for n in crashes]
            yield shot(
                seed, cameras, frame, "Both cars execute their own recorded controls.", counters, titles
            )
        totals = [
            f"{r['best_life']} points   ·   {r['crashes']} crash" + ("" if r["crashes"] == 1 else "es")
            for r in (left_result, rows[1]["trial"])
        ]
        finish = shot(
            seed,
            cameras,
            2396,
            "Two minutes per driver. The points below are each car’s best single life.",
            totals,
            titles,
        )
        for _ in range(31):
            yield finish
    yield from later_split(root, result["roads"]["confirm11"])
    image = Image.new("RGB", (960, 620), BG)
    draw = ImageDraw.Draw(image)
    label(draw, 30, 25, "Four familiar roads", 35, strong=True)
    label(draw, 30, 91, "Best score in one life, followed by crashes over two minutes.", 21, color=MUTED)
    for x, title in ((30, "Road"), (218, "Contest download"), (465, "Always cap"), (688, "Use health")):
        label(draw, x, 179, title, 22, strong=True)
    for i, (n, row) in enumerate(result["roads"].items()):
        y = 243 + 64 * i
        label(draw, 30, y, str(row["seed"]), 22, color=MUTED)
        for x, d in ((218, row["release"]), (465, cap_rows[n]["trial"]), (688, row["trial"])):
            label(draw, x, y, f"{d['best_life']}   /   {d['crashes']}", 25, color=ACCENT, strong=True)
    label(draw, 30, 532, "These four roads were used to develop the driver.", 21, color=MUTED)
    for _ in range(48):
        yield image


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for key in ("prior_recordings", "pilot_recordings", "output"):
        cli.add_argument(key, type=Path)
    a = cli.parse_args()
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
        "960x620",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(a.output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        for image in render(a.prior_recordings, a.pilot_recordings):
            writer.stdin.write(image.tobytes())
        writer.stdin.close()
        if writer.wait():
            raise SystemExit("Video encoding failed")
