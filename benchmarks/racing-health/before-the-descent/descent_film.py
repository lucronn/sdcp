"""Render the original road cameras, the edge at 37.40 seconds and all eleven paired races."""

from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from exposure import HERE, read

sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from film import Camera
from obstacle_film import GREEN, INK, MUTED, PAPER, text

FPS = 10
PANEL = (72, 548)


def cameras(root, name, row):
    folder = root / ("repeat" if "original_clock" in row else "roads") / name
    return tuple(Camera(folder / (name + "-" + role)) for role in ("release", "trial"))


def pair_view(canvas, draw, views, times, footers):
    for x, title, camera, tick, footer in zip(
        PANEL, ("Original driver", "One outward tick"), views, times, footers
    ):
        text(draw, x, 112, title, 25, INK, True)
        canvas.paste(camera.at(min(tick, max(camera.frames)), 336), (x, 152))
        text(draw, x, 515, footer, 23, GREEN, True)


def end(row):
    return (
        (row["crash_frames"][0], row["cards"][0])
        if row["cards"]
        else (2400, row["final"])
    )


def movie(root, out):
    report = read(HERE / "results.json")
    primary, fresh = (report[k] for k in ("primary", "unseen"))
    race = primary["roads"]["width06"]
    views = cameras(root, "width06", race)
    choice = race["decisions"]["trial"]["events"][0]
    event = choice["frame"]
    assert (
        event == 748
        and views[0].frames[event] == views[1].frames[event] == choice["image"]
    )
    board = views[0].at(event, 256).copy()
    crop = (94, 110, 158, 174)
    detail = board.crop(crop).resize((320, 320), Image.Resampling.NEAREST)
    annot = ImageDraw.Draw(detail)
    x0, y0, x1, y1 = choice["orange"]
    annot.rectangle(
        (
            (x0 - crop[0]) * 5 - 4,
            (y0 - crop[1]) * 5 - 4,
            (x1 - crop[0]) * 5 + 3,
            (y1 - crop[1]) * 5 + 3,
        ),
        outline="#a33e12",
        width=3,
    )
    former, trial = race["release"], race["trial"]
    ends = [end(r) for r in (former, trial)]
    others = [
        (name, row)
        for group in (fresh, primary)
        for name, row in group["roads"].items()
        if name != "width06"
        and row["comparison"]["first_different_request"] is not None
    ]
    other_name, other = max(
        others,
        key=lambda item: (
            abs(item[1]["trial"]["best"] - item[1]["release"]["best"]),
            item[0],
        ),
    )
    other_views = cameras(root, other_name, other)
    other_tick = other["comparison"]["first_different_request"]
    command = [
        "ffmpeg",
        "-y",
        "-v",
        "error",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        "960x600",
        "-framerate",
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
        str(out),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for i in range(43 * FPS):
            t = i / FPS
            canvas = Image.new("RGB", (960, 600), PAPER)
            d = ImageDraw.Draw(canvas)
            if t < 7:
                text(
                    d,
                    42,
                    30,
                    "The car was keeping pace with an obstacle",
                    38,
                    INK,
                    True,
                )
                text(
                    d,
                    44,
                    95,
                    "Road 259721   /   original camera at 37.40 seconds",
                    21,
                    MUTED,
                )
                canvas.paste(detail, (44, 173))
                text(d, 399, 175, "Orange moves down 6 pixels per tick.", 25, INK, True)
                text(d, 399, 231, "So does the car.", 25)
                text(d, 399, 295, "Four more down ticks keep its edge", 25)
                text(d, 399, 332, "beside the orange square.", 25)
                text(
                    d,
                    399,
                    414,
                    "I changed the first tick to a right turn.",
                    23,
                    GREEN,
                    True,
                )
                text(
                    d,
                    44,
                    545,
                    "Magnified player camera. The outline marks the measured orange component.",
                    19,
                    MUTED,
                )
            elif t < 18:
                tick = event - 4 + (i - 7 * FPS) // 5
                text(d, 40, 25, "One turn, on the same race clock", 39, INK, True)
                text(
                    d,
                    42,
                    80,
                    f"Both cameras at {tick / 20:.2f} seconds   ·   1/10 game speed",
                    21,
                    MUTED,
                )
                pair_view(
                    canvas,
                    d,
                    views,
                    (tick, tick),
                    ("Down   Down   Down   Down", "Right   Down   Down   Down"),
                )
                text(
                    d,
                    42,
                    568,
                    "The labels show the four keys requested at 37.40 s.",
                    17,
                    MUTED,
                )
            elif t < 23:
                text(d, 40, 25, "Where the first life ended", 39, INK, True)
                text(d, 42, 80, "Each panel now shows its own time.", 21, MUTED)
                pair_view(
                    canvas,
                    d,
                    views,
                    [n for n, _ in ends],
                    [f"{v} points   ·   {n / 20:.2f} s" for n, v in ends],
                )
                text(
                    d,
                    42,
                    568,
                    "A life that reaches two minutes is scored from its last delivered camera.",
                    17,
                    MUTED,
                )
            elif t < 30:
                tick = min(other_tick - 4 + (i - 23 * FPS) // 3, 2396)
                text(d, 40, 25, "The same rule on another road", 39, INK, True)
                text(
                    d,
                    42,
                    80,
                    f"Road {other['seed']}   ·   {tick / 20:.2f} seconds   ·   First changed turn at {other_tick / 20:.2f} s",
                    21,
                    MUTED,
                )
                pair_view(
                    canvas,
                    d,
                    other_views,
                    (tick, tick),
                    [
                        f"Best life   {other[role]['best']} points"
                        for role in ("release", "trial")
                    ],
                )
                text(d, 42, 568, "Both runs had the full two minutes.", 17, MUTED)
            elif t < 35:
                tick = other["release"]["crash_frames"][0]
                assert not other["trial"]["crash_frames"]
                text(
                    d, 40, 25, "One car crashed. The other kept scoring.", 39, INK, True
                )
                text(
                    d,
                    42,
                    80,
                    f"Road {other['seed']}   ·   Both cameras at {tick / 20:.2f} seconds",
                    21,
                    MUTED,
                )
                pair_view(
                    canvas,
                    d,
                    other_views,
                    (tick, tick),
                    (
                        f"First crash   ·   {other['release']['cards'][0]} points",
                        f"Reached {other['trial']['final']} by the limit",
                    ),
                )
            else:
                text(d, 42, 35, "What happened on all eleven roads?", 40, INK, True)
                text(
                    d,
                    44,
                    103,
                    "Best pictured score per road, summed for the eight new roads.",
                    21,
                    MUTED,
                )
                for x, label in (
                    (48, "Road"),
                    (342, "Original driver"),
                    (640, "One outward tick"),
                ):
                    text(d, x, 172, label, 24, MUTED, True)
                for idx, row in enumerate(primary["roads"].values()):
                    y = 228 + idx * 54
                    text(d, 48, y, str(row["seed"]), 27, INK, True)
                    for x, role in ((343, "release"), (641, "trial")):
                        text(d, x, y, str(row[role]["best"]), 28, INK, True)
                y = 417
                text(d, 48, y, "8 new roads", 27, INK, True)
                for x, role in ((343, "release"), (641, "trial")):
                    v = fresh["totals"][role]
                    text(d, x, y, f"{v['best']:,} points", 27, GREEN, True)
                    text(d, x, y + 45, f"{v['crashes']} crashes", 21, MUTED)
                text(
                    d,
                    45,
                    550,
                    f"Steering changed on {len(fresh['changed'])} of the 8 new roads.",
                    22,
                )
            enc.stdin.write(canvas.tobytes())
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("The film encoder failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("output", type=Path)
    a = p.parse_args()
    movie(a.root, a.output)
