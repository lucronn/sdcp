"""Show the same two-minute trial winning one new road and losing another."""

import argparse
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera, FPS, PAPER, GREEN, MUTED, text


def render(root, output):
    rows = json.loads((HERE / "unseen.json").read_bytes())
    known = json.loads((HERE / "primary.json").read_bytes())
    ids = json.loads((HERE / "courses.json").read_bytes())["unseen"]
    repeats = (
        json.loads((HERE / "repeats.json").read_bytes()).get("unseen", [])
        if (HERE / "repeats.json").exists()
        else []
    )
    scenes = []
    for name, crashed, title in [
        ("height1", "release", "A clean finish on a new road"),
        ("height7", "trial", "The same rule cost a different finish"),
    ]:
        folder = root / ("unseen-repeat" if name in repeats else "unseen") / name
        pair = rows["roads"][name]
        assert all(pair[r]["complete"] for r in ("release", "trial"))
        cameras = [
            Camera(folder / (name + "-" + role)) for role in ("release", "trial")
        ]
        scenes.append(
            (title, ids[name], pair[crashed]["crash_frames"][0], cameras, pair)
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
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for f in range(24 * FPS):
            canvas = Image.new("RGB", (1280, 720), PAPER)
            d = ImageDraw.Draw(canvas)
            if f < 16 * FPS:
                title, road, crash, views, pair = scenes[f // (8 * FPS)]
                tick = crash - 4 * FPS + f % (8 * FPS)
                text(d, 48, 28, title, 48, bold=True)
                text(
                    d,
                    50,
                    100,
                    f"Off Line   /   road {road}   /   race clock {tick / FPS:.2f} seconds",
                    26,
                    MUTED,
                )
                for i, (role, name) in enumerate(
                    (
                        ("release", "Current contest driver"),
                        ("trial", "New steering rule"),
                    )
                ):
                    x = 94 + 614 * i
                    text(d, x, 162, name, 30, GREEN, True)
                    canvas.paste(views[i].at(tick, 412), (x, 211))
                    r = pair[role]
                    text(
                        d,
                        x,
                        646,
                        f"{r['best']} points   /   {r['crashes']} crash"
                        + ("" if r["crashes"] == 1 else "es"),
                        30,
                        bold=True,
                    )
            else:
                text(d, 50, 34, "Twelve roads. One rule for every turn.", 48, bold=True)
                text(
                    d,
                    52,
                    110,
                    "If a wider turn costs points, the trial counts its up and down presses before taking it.",
                    25,
                    MUTED,
                )
                for x, h in zip(
                    (60, 550, 918),
                    ("Two-minute practice", "Current driver", "New rule"),
                ):
                    text(d, x, 218, h, 30, GREEN, True)
                for y, label, data in [
                    (295, "Four familiar roads", known["totals"]),
                    (435, "Eight new roads", rows["totals"]),
                ]:
                    text(d, 60, y, label, 33, bold=True)
                    for i, role in enumerate(("release", "trial")):
                        r = data[role]
                        x = 550 + 368 * i
                        text(d, x, y, f"{r['best']:,} points", 33, bold=True)
                        text(
                            d,
                            x,
                            y + 58,
                            f"{r['crashes']} crash"
                            + ("" if r["crashes"] == 1 else "es"),
                            26,
                            MUTED,
                        )
                text(
                    d,
                    55,
                    645,
                    "Each road contributes the best score shown in one life.",
                    25,
                    MUTED,
                )
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("captures", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    render(a.captures, a.output)
