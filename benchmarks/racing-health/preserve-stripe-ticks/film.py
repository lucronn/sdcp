"""Compare all three cars on the known scoring stripe and both entrants on a new road."""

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


def render(root, historical, output):
    courses = read(HERE / "courses.json")
    reports = {g: read(HERE / (g + ".json")) for g in courses}
    repeats = read(HERE / "repeats.json") if (HERE / "repeats.json").exists() else {}
    previous = HERE.parent / read(HERE / "prior-study.json")["study"]
    shared_history = read(HERE / "same-road.json")

    def camera(group, road, role):
        group = group + "-repeat" if road in repeats.get(group, []) else group
        return Camera(root / group / road / (road + "-" + role))

    known_scenes = []
    for known, title, decision in [
        ("open6", "What was the cost of staying on the stripe?", 96),
        ("timing3", "The next decision on the 301-point road", 348),
    ]:
        old = read(previous / "primary.json")["roads"][known]["trial"]
        earlier = Camera(historical / "primary" / known / (known + "-trial"))
        measured = reports["primary"]["roads"][known]
        cars = [
            (camera("primary", known, "release"), measured["release"], "Released"),
            (earlier, old, "Previous wider turn"),
            (
                camera("primary", known, "trial"),
                measured["trial"],
                "Protect the stripe",
            ),
        ]
        crash = (old["crash_frames"] or measured["release"]["crash_frames"])[0]
        caption = ""
        if known == "open6":
            vetoes = shared_history[known]["vetoes"]
            if vetoes and len({v["picture"] for v in vetoes}) == 1:
                leads = [v["ticks_to_next_crash"] for v in vetoes]
                if all(t is not None for t in leads):
                    caption = (
                        f"Same picture on {len({v['life'] for v in vetoes})} lives. The car kept the stripe. "
                        f"It crashed {min(leads) / FPS:.2f}–{max(leads) / FPS:.2f} seconds later each time."
                    )
        known_scenes.append(
            (courses["primary"][known], title, decision, crash, cars, caption)
        )
    new = reports["unseen"]["roads"]
    other = max(
        new, key=lambda n: abs(new[n]["trial"]["best"] - new[n]["release"]["best"])
    )
    pair = [
        (camera("unseen", other, role), new[other][role], label)
        for role, label in [("release", "Released"), ("trial", "Protect the stripe")]
    ]
    diff = sorted(set(pair[0][1]["crash_frames"]) ^ set(pair[1][1]["crash_frames"]))
    event = (
        diff[0]
        if diff
        else reports["unseen"]["comparisons"][other]["first_different_picture"] or 100
    )
    common = pair[0][0].frames.keys() & pair[1][0].frames.keys()
    start = min(
        (t for t in common if all(f in common for f in range(t, t + 8 * FPS))),
        key=lambda t: abs(t - max(1, event - 5 * FPS)),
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for i in range(26 * FPS):
            canvas = Image.new("RGB", (1280, 720), PAPER)
            d = ImageDraw.Draw(canvas)
            if i < 14 * FPS:
                scene, local = divmod(i, 7 * FPS)
                seed, title, decision, crash, cars, caption = known_scenes[scene]
                early = local < 3 * FPS
                tick = (
                    decision - 12 + local // 2
                    if early
                    else crash - 36 + local - 3 * FPS
                )
                text(d, 42, 26, title, 44, bold=True)
                text(
                    d,
                    44,
                    100,
                    f"Road {seed}   /   Game clock {tick / FPS:.2f} s   /   "
                    + ("Half speed" if early else "Original speed"),
                    25,
                    MUTED,
                )
                for j, (cam, row, label) in enumerate(cars):
                    x = 42 + 412 * j
                    text(d, x, 182, label, 28, bold=True)
                    canvas.paste(cam.at(tick, 356), (x, 232))
                    count = row["crashes"]
                    text(
                        d,
                        x,
                        623,
                        f"{row['best']} points · {count} crash"
                        + ("" if count == 1 else "es"),
                        25,
                        GREEN if j == 2 else INK,
                        True,
                    )
                if caption:
                    text(d, 43, 674, caption, 23, MUTED)
            elif i < 20 * FPS:
                tick = start + i - 14 * FPS
                text(d, 44, 28, "The biggest score change on a new road", 46, bold=True)
                text(
                    d,
                    46,
                    102,
                    f"Road {courses['unseen'][other]}   /   Game clock {tick / FPS:.2f} s   /   Original speed",
                    26,
                    MUTED,
                )
                for j, (cam, row, label) in enumerate(pair):
                    x = 98 + 610 * j
                    text(d, x, 169, label, 30, bold=True)
                    canvas.paste(cam.at(tick, 392), (x, 217))
                    count = row["crashes"]
                    text(
                        d,
                        x,
                        638,
                        f"{row['best']} points · {count} crash"
                        + ("" if count == 1 else "es"),
                        27,
                        GREEN if count == 0 else INK,
                        True,
                    )
            else:
                text(d, 43, 35, "29 roads. Two minutes per driver.", 49, bold=True)
                text(
                    d,
                    44,
                    110,
                    "Each road contributes the best score shown in one life.",
                    26,
                    MUTED,
                )
                for x, label in [
                    (52, "Roads"),
                    (465, "Released"),
                    (875, "Protect the stripe"),
                ]:
                    text(d, x, 216, label, 29, MUTED, True)
                for j, (g, label) in enumerate(
                    [("primary", "21 familiar"), ("unseen", "8 new")]
                ):
                    y = 307 + 146 * j
                    text(d, 52, y, label, 32, bold=True)
                    for x, role in [(465, "release"), (875, "trial")]:
                        row = reports[g]["totals"][role]
                        text(d, x, y, f"{row['best']:,} points", 33, bold=True)
                        text(d, x, y + 52, f"{row['crashes']} crashes", 27, MUTED)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("ffmpeg failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for key in ("recordings", "previous", "output"):
        p.add_argument(key, type=Path)
    a = p.parse_args()
    render(a.recordings.resolve(), a.previous.resolve(), a.output.resolve())
