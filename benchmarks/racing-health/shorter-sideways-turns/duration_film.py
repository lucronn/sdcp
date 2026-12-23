"""Show all three steering durations and the game's photographed scores."""

from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text


def film(root, historical, candidate, output):
    sys.path.insert(0, str(candidate))
    import agent

    data = json.loads((HERE / "results.json").read_bytes())
    assert data["complete"]
    roads = data["roads"]
    choices = json.loads((HERE / "choices.json").read_bytes())
    roles = ("one", "two", "three")
    labels = ("0.05 seconds", "0.10 seconds", "0.15 seconds")
    cameras = {}
    for road, r in roads.items():
        for role in roles:
            path = (
                historical / "roads" / road / (road + "-trial")
                if role == "three"
                else root / data["selected"][role + "-" + road] / (road + "-player")
            )
            cameras[road, role] = Camera(path)

    @lru_cache(maxsize=120)
    def detail(cam, tick):
        raw = (cam.folder / "pictures" / (cam.frames[tick] + ".jpg")).read_bytes()
        c = agent.race_colors(agent.track_image(raw))
        car = agent.track_player(c.car, c.filled)
        if car is None:
            return None
        x, y = car[:2]
        return max(0, min(216, x - 20)), max(0, min(216, y - 20))

    fps = 12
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
        "960x600",
        "-r",
        str(fps),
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
    with subprocess.Popen(args, stdin=subprocess.PIPE) as encoder:
        for i in range(32 * fps):
            t = i / fps
            canvas = Image.new("RGB", (960, 600), PAPER)
            draw = ImageDraw.Draw(canvas)
            if t < 24:
                road = list(roads)[int(t // 12)]
                r = roads[road]
                local = t % 12
                start = choices["one-" + road]["frame"]
                opening = local < 8
                shortest = data["attempts"][data["selected"]["one-" + road]]
                crash = (
                    shortest["crash_frames"][0]
                    if shortest["crash_frames"] and 8 <= local < 10.5
                    else None
                )
                heading = "How much of this turn did the car need?"
                sub = f"Practice road {r['seed']}. The cars start the same turn at {start / 20:.2f} seconds."
                for x, role, label in zip((34, 344, 654), roles, labels, strict=True):
                    cam = cameras[road, role]
                    tick = start - 4 + int(local * 5.8) if opening else max(cam.frames)
                    if crash is not None:
                        tick = crash
                    board = cam.at(tick, 256).copy()
                    zoom = detail(cam, tick) if opening else None
                    if zoom is not None:
                        left, top = zoom
                        tile = board.crop((left, top, left + 40, top + 40))
                        ImageDraw.Draw(board).rectangle(
                            (left, top, left + 39, top + 39), outline="#713248", width=2
                        )
                        canvas.paste(
                            tile.resize((62, 62), Image.Resampling.NEAREST),
                            (x + 194, 427),
                        )
                    text(draw, x, 119, label, 25, GREEN, True)
                    canvas.paste(board, (x, 163))
                    best = r["three"] if role == "three" else r["choices"][role]["best"]
                    caption = (
                        f"{shortest['cards'][0]} at first crash"
                        if crash is not None and role == "one"
                        else f"Best score   {best}"
                    )
                    text(draw, x, 449, caption, 20, INK, True)
                footer = (
                    f"Game clock   {tick / 20:.2f} seconds. After the first move, each car steers from its own camera."
                    if opening
                    else "The final game picture arrives at 119.80 seconds in each two-minute practice."
                )
                if crash is not None:
                    footer = f"At {crash / 20:.2f} seconds the shortest turn reached the crash screen. The other two cars continued."
            else:
                heading = "Two roads, three turn lengths"
                sub = "Best score in each two-minute race. The current driver repeated both earlier scores."
                cols = (36, 282, 470, 635, 795)
                for x, v in zip(
                    cols,
                    ("Course", "Current", "0.05 s", "0.10 s", "0.15 s"),
                    strict=True,
                ):
                    text(draw, x, 169, v, 22, GREEN, True)
                for y, r in zip((246, 315), roads.values(), strict=True):
                    for x, value in zip(
                        cols,
                        (
                            r["seed"],
                            r["original"],
                            r["choices"]["one"]["best"],
                            r["choices"]["two"]["best"],
                            r["three"],
                        ),
                        strict=True,
                    ):
                        text(draw, x, y, str(value), 26, INK, True)
                cap = data["portable_cap"]
                line = (
                    f"The {'0.05' if cap == 'one' else '0.10'}-second limit qualified for the camera-driver test."
                    if cap
                    else "Neither shorter turn qualified for the eight-road test."
                )
                text(draw, 36, 432, line, 24, INK)
                footer = "The printed scores are from organizer practice."
            text(draw, 34, 28, heading, 37, INK, True)
            text(draw, 35, 82, sub, 18, MUTED)
            text(draw, 35, 551, footer, 18, INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Film encoding failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for n in ("root", "historical", "candidate", "output"):
        p.add_argument(n, type=Path)
    a = p.parse_args()
    film(
        *(
            getattr(a, n).resolve()
            for n in ("root", "historical", "candidate", "output")
        )
    )
