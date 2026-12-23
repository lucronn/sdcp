"""Render the original decision pictures, paired organizer cameras and independent-road outcomes."""

from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "stripe-time-by-health"))
from film import ACCENT, BG, Camera, FPS, MUTED, TEXT, font, label, read, shot


def camera(root, row, name, role):
    return Camera(root / ("repeat" if "original_clock" in row else "roads"), name, role, row[role])


def hold(image, frames):
    for _ in range(frames):
        yield image


def enlarged(race, event, seed):
    import agent

    key = event["picture"]
    raw = (race / "pictures" / (key + ".jpg")).read_bytes()
    assert sha256(raw).hexdigest() == key
    track = agent.track_image(raw)
    assert track.size == (256, 256)
    scale = 2
    panel = track.resize((512, 512), Image.Resampling.NEAREST)
    draw = ImageDraw.Draw(panel)
    l, t, r, b = event["obstacle"]
    x, y = event["car"]
    draw.rectangle((scale * l - 2, scale * t - 2, scale * r + 1, scale * b + 1), outline="#333333", width=2)
    draw.rectangle(
        (2 * (x - 8) - 1, 2 * (y - 8) - 1, 2 * (x + 8) + 1, 2 * (y + 8) + 1), outline="#193d67", width=2
    )
    gap = event["front_to_near_edge_px"]
    if gap is not None:
        draw.line((2 * x, 2 * (b - 1), 2 * x, 2 * (y - 8)), fill="#193d67", width=2)
    frame = Image.new("RGB", (960, 620), BG)
    d = ImageDraw.Draw(frame)
    label(d, 26, 16, f"Off Line   /   Road {seed}", 30, strong=True)
    label(d, 790, 21, f"{event['frame'] / 20:.2f} s", 22, color=MUTED)
    frame.paste(panel, (26, 75))
    label(d, 566, 132, "Obstacle width", 23, color=MUTED)
    label(d, 566, 165, f"{r - l} pixels", 42, strong=True)
    label(d, 566, 248, "Car width", 23, color=MUTED)
    label(d, 566, 280, "16 pixels", 42, strong=True)
    if gap is not None:
        label(d, 566, 360, "Distance ahead", 23, color=MUTED)
        label(d, 566, 393, f"{gap} pixels", 42, strong=True)
    else:
        label(d, 566, 360, "Obstacle position", 23, color=MUTED)
        label(d, 566, 393, "Alongside" if t <= y + 8 else "Behind", 42, strong=True)
    label(
        d,
        566,
        506,
        "Took the wider turn" if event["kept_wider"] else "Stayed on the stripe",
        26,
        color=ACCENT,
        strong=True,
    )
    return frame


def actions(cam):
    import json

    return {
        t["frame"]: (t["tool"], t["params"])
        for t in map(json.loads, (cam.race / "turns.jsonl").read_bytes().splitlines())
    }


def comparison(root, previous, name, row, reference, event, use_health_pilot):
    new = camera(root, row, name, "trial")
    old = (
        camera(previous, reference, name, "trial")
        if use_health_pilot
        else camera(root, row, name, "release")
    )
    tick = event["frame"]
    pictures = (old, new)
    left, right = map(actions, pictures)
    assert next(i for i in left if left[i] != right[i]) == tick
    assert all(old.hashes[i] == new.hashes[i] for i in range(1, tick + 1))
    assert event["picture"] == new.hashes[tick]
    titles = ("Earlier health pilot" if use_health_pilot else "Contest download", "Uses obstacle width")
    yield from hold(enlarged(new.race, event, row["seed"]), 35)
    wider = event["kept_wider"]
    choices = (
        ("Stayed on the stripe", "Took the wider turn")
        if wider
        else ("Took the wider turn", "Stayed on the stripe")
    )
    yield from hold(
        shot(row["seed"], pictures, tick, "The drivers choose on the same picture.", choices, titles), 22
    )
    for i in range(tick + 2, min(tick + 122, 2397), 3):
        yield shot(
            row["seed"], pictures, i, "Original game cameras after the two choices.", ("", ""), titles
        )
    rows = (reference["trial"] if use_health_pilot else row["release"], row["trial"])
    scores = tuple(
        f"{s['best_life']} points  /  {s['crashes']} crash" + ("" if s["crashes"] == 1 else "es")
        for s in rows
    )
    yield from hold(
        shot(
            row["seed"],
            pictures,
            2396,
            "Best score in one life and crashes over two minutes.",
            scores,
            titles,
        ),
        28,
    )


def repeated_finish(root, name, row):
    game = row["trial"]
    cam = camera(root, row, name, "trial")
    assert row["first_different_control"] is None and row["first_different_image"] is None
    crashes = game["crash_frames"][:2]
    scores = game["pictured_card_scores"][:2]
    assert len(crashes) == len(scores) == 2
    for offset in range(-60, 1, 2):
        frame = Image.new("RGB", (960, 620), BG)
        draw = ImageDraw.Draw(frame)
        label(draw, 28, 20, f"Two lives on road {row['seed']}", 33, strong=True)
        label(
            draw,
            28,
            78,
            "Both notebooks drove this road identically. These are the trial’s two crashes.",
            21,
            color=MUTED,
        )
        for x, life, crash, points in zip(
            (28, 510), ("First life", "Second life"), crashes, scores, strict=True
        ):
            tick = crash + offset
            label(draw, x, 125, f"{life}  /  {tick / 20:.2f} s", 24, strong=True)
            frame.paste(cam.image(tick), (x, 169))
            if offset == 0:
                label(draw, x, 569, f"{points} points", 23, color=ACCENT, strong=True)
        yield frame
    yield from hold(frame, 30)


def render(root, previous):
    results = read(HERE / "results.json")
    known = results["controls"]["roads"]
    previous_roads = read(HERE.parent / "stripe-time-by-health/results.json")["roads"]
    approaches = read(HERE / "approaches.json")
    for name in ("height1", "confirm11"):
        row = known[name]
        original = approaches[str(row["seed"])]["events"][-1]
        (event,) = [e for e in row["width_choices"]["events"] if e["frame"] == original["frame"]]
        assert event == original
        yield from comparison(root, previous, name, row, previous_roads[name], event, name == "confirm11")
    fresh = results["fresh"]
    if fresh["changed_steering"]:
        name = fresh["changed_steering"][0]
        row = fresh["roads"][name]
        event = next(e for e in row["width_choices"]["events"] if not e["kept_wider"])
        yield from comparison(root, previous, name, row, {}, event, False)
    else:
        name, row = min(fresh["roads"].items(), key=lambda item: item[1]["trial"]["best_life"])
        yield from repeated_finish(root, name, row)
    frame = Image.new("RGB", (960, 620), BG)
    d = ImageDraw.Draw(frame)
    label(d, 32, 30, "Twelve new practice roads", 39, strong=True)
    label(d, 32, 107, "Each driver had two minutes per road.", 23, color=MUTED)
    label(d, 360, 194, "Contest download", 23, strong=True)
    label(d, 660, 194, "Uses obstacle width", 23, strong=True)
    for i, (field, title) in enumerate(
        (("best_life", "Best lives added up"), ("crashes", "Total crashes"))
    ):
        y = 265 + 81 * i
        label(d, 32, y, title, 25, color=MUTED)
        for x, role in ((360, "release"), (660, "trial")):
            label(d, x, y, f"{fresh['totals'][role][field]:,}", 34, color=ACCENT, strong=True)
    label(
        d,
        32,
        490,
        f"Different steering on {len(fresh['changed_steering'])} of 12 new roads.",
        26,
        strong=True,
    )
    yield from hold(frame, 48)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("recordings", "health_recordings", "participant", "output"):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    sys.path.insert(0, str(a.participant.resolve()))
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        for frame in render(a.recordings, a.health_recordings):
            enc.stdin.write(frame.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise SystemExit("Video encoding failed")
