"""Render synchronized game cameras, including the largest loss on a previously clean course."""

import json
import subprocess
import sys
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent

sys.path.insert(0, str(HERE.parent / "hold-the-racing-escape"))
from escape_film import Camera, FPS, GREEN, INK, MUTED, PAPER, pair, text


def film(root, candidate, output):
    sys.path.insert(0, str(candidate))
    import agent

    report = json.loads((HERE / "results.json").read_bytes())
    assert report["complete"]
    rows = report["roads"]
    targets = [name for name, row in rows.items() if row.get("registered_reproduced")]
    assert len(targets) == 2

    def runners(name):
        row = rows[name]
        return [row["attempts"][row["selected"]][role] for role in ("release", "trial")]

    def loss(name):
        a, b = runners(name)
        return a["best"] - b["best"]

    others = [name for name in rows if name not in targets and rows[name]["events"]]
    third = max(others, key=loss) if others else None
    names = targets + ([third] if third else [])
    cameras = {
        name: [
            Camera(root / rows[name]["selected"] / name / (name + "-" + role))
            for role in ("release", "trial")
        ]
        for name in names
    }

    @lru_cache(maxsize=128)
    def detail(name, role, tick):
        cam = cameras[name][role]
        raw = (cam.folder / "pictures" / (cam.frames[tick] + ".jpg")).read_bytes()
        colors = agent.race_colors(agent.track_image(raw))
        car = agent.track_player(colors.car, colors.filled)
        return {"car": car[:2]} if car is not None else None

    section = 12
    summary = section * len(names)
    encoder_args = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "960x600",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(encoder_args, stdin=subprocess.PIPE) as encoder:
        for frame in range((summary + 8) * FPS):
            at = frame / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            draw = ImageDraw.Draw(canvas)
            if at < summary:
                name = names[int(at // section)]
                row = rows[name]
                old, new = runners(name)
                cams = cameras[name]
                local = at % section
                heading = (
                    "The racer finds the first escape"
                    if name == targets[0]
                    else "It finds the second escape"
                    if name == targets[1]
                    else "What happened on a previously clean road"
                )
                sub = f"Practice road {row['seed']}. Each car chooses its own moves from the game camera."
                first = row["events"][0]["frame"]
                tick = max(4, min(2396, first - 8 + int(local * 7)))
                if local < 7:
                    ticks = [tick, tick]
                    samples = [detail(name, i, tick) for i in range(2)]
                    captions = ["Original steering", "New steering"]
                    footer = f"The first different reply came at {first / 20:.2f} seconds. Each reply covers 0.20 seconds."
                else:
                    ticks = [
                        (r["crash_frames"] or [max(c.frames)])[0]
                        for r, c in zip((old, new), cams, strict=True)
                    ]
                    samples = [None, None]
                    captions = [
                        f"{r['cards'][0]} points at first crash"
                        if r["cards"]
                        else f"{r['best']} points at finish"
                        for r in (old, new)
                    ]
                    footer = "Each camera stops at its own first crash or the end of the two-minute practice."
                pair(
                    canvas,
                    draw,
                    cams,
                    ticks,
                    ("Current driver", "New driver"),
                    samples,
                    captions,
                )
            else:
                heading = "How the two drivers finished"
                sub = "Each score is the best life in a two-minute race, added across the courses."
                totals = report["totals_on_complete_pairs"]
                for x, value in zip(
                    (39, 550, 748),
                    ("All measured courses", "Current", "New"),
                    strict=True,
                ):
                    text(draw, x, 182, value, 24, GREEN, True)
                for y, label, metric in (
                    (251, "Combined best scores", "best"),
                    (322, "Crashes", "crashes"),
                ):
                    for x, value in zip(
                        (39, 550, 748),
                        (
                            label,
                            f"{totals['release'][metric]:,}",
                            f"{totals['trial'][metric]:,}",
                        ),
                        strict=True,
                    ):
                        text(draw, x, y, value, 30, INK, True)
                clean = [runners(name) for name in rows if not runners(name)[0]["cards"]]
                lower = sum(new["best"] < old["best"] for old, new in clean)
                line = f"The new driver scored lower on {lower} of the {len(clean)} previously clean roads."
                text(draw, 39, 445, line, 25, INK)
                footer = "The same notebook drove every road. Both recovered runs matched the earlier winning footage."
            text(draw, 38, 24, heading, 38, INK, True)
            text(draw, 39, 77, sub, 19, MUTED)
            text(draw, 39, 552, footer, 18, INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The race film could not be encoded")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for arg in ("root", "candidate", "output"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    film(args.root.resolve(), args.candidate.resolve(), args.output.resolve())
