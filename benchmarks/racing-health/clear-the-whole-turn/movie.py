"""Render the photographed steering choice, two native runs and the complete road totals."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera, FPS, GREEN, INK, MUTED, PAPER, text


def read(path):
    return json.loads(path.read_bytes())


def score(r):
    count = r["crashes"]
    return f"{r['best']:,} points · {count} " + ("crash" if count == 1 else "crashes")


def render(root, previous, output):
    results = read(HERE / "outcome.json")
    groups = {g: read(HERE / (g + ".json")) for g in ("primary", "unseen")}
    courses = read(HERE / "courses.json")
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").is_file() else {}
    name = "open6"
    oldcam = Camera(previous / "primary" / name / (name + "-trial"))

    def camera(g, n, role):
        batch = g + "-repeat" if n in repeats.get(g, []) else g
        return Camera(root / batch / n / (n + "-" + role))

    newcam = camera("primary", name, "trial")
    known = results["known"][name]
    oldrow, newrow = (known["scores"][k] for k in ("stripe", "sustained"))
    events = read(HERE / "earlier-contacts.json")[name]["events"]
    cue = next(e for e in events if e["clear_at_a_cost"])
    assert oldcam.frames[cue["frame"]] == cue["picture"]
    loss = "order4"
    loss_row = results["known"][loss]["scores"]
    loss_pair = [
        (
            Camera(previous / "primary" / loss / (loss + "-trial")),
            "Previous stripe rule",
            loss_row["stripe"],
        ),
        (
            camera("primary", loss, "trial"),
            "Clear repeated contact",
            loss_row["sustained"],
        ),
    ]
    crash_tick = loss_row["sustained"]["first_crash"]
    seen = groups["unseen"]["roads"]
    best = max(
        seen, key=lambda n: abs(seen[n]["trial"]["best"] - seen[n]["release"]["best"])
    )
    left, right = (camera("unseen", best, r) for r in ("release", "trial"))
    crash = sorted(
        set(seen[best]["release"]["crash_frames"])
        ^ set(seen[best]["trial"]["crash_frames"])
    )
    event = (
        crash[0]
        if crash
        else groups["unseen"]["comparisons"][best]["first_different_picture"] or 100
    )
    common = left.frames.keys() & right.frames.keys()
    start = min(
        (t for t in common if all(t + i in common for i in range(6 * FPS))),
        key=lambda t: abs(t - max(1, event - 3 * FPS)),
    )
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
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as process:
        for frame in range(30 * FPS):
            canvas = Image.new("RGB", (1280, 720), PAPER)
            d = ImageDraw.Draw(canvas)
            if frame < 5 * FPS:
                text(d, 42, 28, "What can the car see at 4.80 seconds?", 46, bold=True)
                text(
                    d,
                    44,
                    110,
                    "One pictured road. Two possible steering programs.",
                    27,
                    MUTED,
                )
                canvas.paste(oldcam.at(cue["frame"], 414), (48, 211))
                for y, label, key in (
                    (214, "Stay on the stripe", "ordinary"),
                    (420, "Take the wider turn", "wider"),
                ):
                    text(d, 535, y, label, 33, bold=True)
                    for j, c in enumerate(cue[key]):
                        x = 535 + 153 * j
                        fill = "#a54a2b" if c == "E" else GREEN
                        d.rounded_rectangle(
                            (x, y + 65, x + 137, y + 126),
                            radius=8,
                            outline=fill,
                            width=3,
                        )
                        text(
                            d,
                            x + 23,
                            y + 82,
                            "Brush" if c == "E" else "Clear",
                            25,
                            fill,
                            True,
                        )
                text(
                    d,
                    45,
                    656,
                    "Each box is 50 ms of projected travel from this camera picture.",
                    25,
                    MUTED,
                )
            elif frame < 24 * FPS:
                known_scene = frame < 12 * FPS
                if known_scene:
                    tick = cue["frame"] - 28 + frame - 5 * FPS
                    pair = [
                        (oldcam, "Previous stripe rule", oldrow),
                        (newcam, "Clear repeated contact", newrow),
                    ]
                    title = "The turn that preceded 21 crashes"
                    seed = courses["primary"][name]
                elif frame < 18 * FPS:
                    tick = crash_tick - 3 * FPS + frame - 12 * FPS
                    pair = loss_pair
                    title = f"A clean finish became a crash at {crash_tick / FPS:.2f} seconds"
                    seed = courses["primary"][loss]
                else:
                    tick = start + frame - 18 * FPS
                    pair = [
                        (left, "Released notebook", seen[best]["release"]),
                        (right, "Clear repeated contact", seen[best]["trial"]),
                    ]
                    title = "The largest score change on a new road"
                    seed = courses["unseen"][best]
                text(d, 42, 26, title, 47, bold=True)
                text(
                    d,
                    44,
                    106,
                    f"Road {seed}   /   Game clock {tick / FPS:.2f} s   /   Original speed",
                    26,
                    MUTED,
                )
                for j, (cam, label, row) in enumerate(pair):
                    x = 90 + j * 615
                    text(d, x, 171, label, 29, bold=True)
                    canvas.paste(cam.at(tick, 388), (x, 220))
                    text(
                        d,
                        x,
                        633,
                        score(row),
                        28,
                        GREEN if row["crashes"] == 0 else INK,
                        True,
                    )
            else:
                text(d, 42, 33, "24 races. Two minutes each.", 50, bold=True)
                text(
                    d,
                    44,
                    119,
                    "Points are the best score seen in one life on each road.",
                    27,
                    MUTED,
                )
                for x, label in [
                    (46, "Roads"),
                    (466, "Released"),
                    (865, "Clear repeated contact"),
                ]:
                    text(d, x, 220, label, 28, MUTED, True)
                for j, (g, label) in enumerate(
                    [("primary", "4 familiar"), ("unseen", "8 new")]
                ):
                    y = 310 + 141 * j
                    text(d, 45, y, label, 34, bold=True)
                    for x, r in [(466, "release"), (865, "trial")]:
                        row = results["totals"][g][r]
                        text(d, x, y, f"{row['best']:,} points", 34, bold=True)
                        text(d, x, y + 54, f"{row['crashes']} crashes", 28, MUTED)
            process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for n in ("recordings", "prior_recordings", "output"):
        p.add_argument(n, type=Path)
    args = p.parse_args()
    render(
        args.recordings.resolve(),
        args.prior_recordings.resolve(),
        args.output.resolve(),
    )
