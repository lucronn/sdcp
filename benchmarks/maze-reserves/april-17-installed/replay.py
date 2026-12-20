"""Render a score history and the original saved game pictures from an April practice archive."""

import json
import subprocess
import sys
import tarfile
from bisect import bisect_right
from io import BytesIO
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "maze-exits"))
from maze_pixels import HEIGHT, WIDTH, read_picture, walking_distances

FONTS = HERE.parents[2] / "site/fonts"
BACKGROUND = "#10232b"
TEXT = "#f6f5e9"
MUTED = "#bbc9c8"
GOLD = "#ffcb63"
GREEN = "#7ce5b7"
FPS, W, H = 12, 1080, 608


def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


TITLE, MEDIUM, SMALL, TINY = font(44, True), font(28, True), font(22), font(17)


def clock(seconds):
    seconds = int(seconds)
    return f"{seconds // 60}:{seconds % 60:02d}"


def source_data(archive):
    with tarfile.open(archive, "r:xz") as files:
        game = json.load(files.extractfile("practice.json"))
        rows = [json.loads(line) for line in files.extractfile("turns.jsonl")]
        images = {}
        events = []
        for life in game["maze_attempts"]:
            for name, tag in (
                ("opening", "Opening"),
                ("peak", "Best in this attempt"),
                ("depletion", "Charge depleted"),
            ):
                point = life[name]
                if point:
                    file = point["image"]
                    images[file] = Image.open(
                        BytesIO(files.extractfile(file).read())
                    ).convert("RGB")
                    events.append((point["seconds"], life["ordinal"], tag, file))
        peak = game["practice_score"]["picture"]
        jpeg = files.extractfile(peak["image"]).read()
    return game, rows, images, sorted(events, key=lambda row: row[0]), peak, jpeg


def history_frame(seconds, game, series, times, pictures, events, event_times, scale):
    screen = Image.new("RGB", (W, H), BACKGROUND)
    draw = ImageDraw.Draw(screen)
    draw.text((40, 28), "Ten minutes on the April maze", font=TITLE, fill=TEXT)
    draw.text(
        (42, 90),
        "Score read from the game screen  ·  Mac practice",
        font=SMALL,
        fill=MUTED,
    )
    x, y, width, height = 78, 210, 467, 216
    for tick in range(0, scale + 1, 100):
        yy = y + height - height * tick / scale
        draw.line((x, yy, x + width, yy), fill="#3e5459")
        draw.text((x - 10, yy), str(tick), font=TINY, fill=MUTED, anchor="rm")
    for minute in range(0, 11, 2):
        xx = x + width * minute / 10
        draw.text(
            (xx, y + height + 8), str(minute) + "m", font=TINY, fill=MUTED, anchor="mt"
        )
    upto = bisect_right(times, seconds)
    points = []
    for t, v in series[:upto]:
        xx, yy = x + width * t / 600, y + height - height * v / scale
        if points:
            points.append((xx, points[-1][1]))
        points.append((xx, yy))
    if points:
        points.append((x + width * seconds / 600, points[-1][1]))
    if len(points) > 1:
        draw.line(points, fill=GOLD, width=3)
    if points:
        xx, yy = points[-1]
        draw.ellipse((xx - 4, yy - 4, xx + 4, yy + 4), fill=TEXT)
    draw.text((42, 151), "Score", font=MEDIUM, fill=TEXT)
    event_index = bisect_right(event_times, seconds) - 1
    if event_index >= 0:
        time, ordinal, tag, file = events[event_index]
        image = pictures[file]
        screen.paste(image, (565, 178))
        draw.text((565, 482), f"Attempt {ordinal}  ·  {tag}", font=SMALL, fill=TEXT)
        draw.text(
            (565, 517), f"Original picture at {clock(time)}", font=TINY, fill=MUTED
        )
    draw.text(
        (42, 495),
        clock(seconds) + " / " + clock(game["game_s"]),
        font=MEDIUM,
        fill=GOLD,
    )
    return screen


def battery_frame(peak, jpeg):
    board, hud = read_picture(BytesIO(jpeg))
    assert hud["score"] == peak["score"]
    steps = walking_distances(board)["battery"]
    start = board.index("@")
    # The Manhattan lower bound equals the verified walking distance for this picture.
    sx, sy = start % WIDTH, start // WIDTH
    targets = [
        i
        for i, c in enumerate(board)
        if c == "b" and abs(i % WIDTH - sx) + abs(i // WIDTH - sy) == steps
    ]
    assert len(targets) == 1 and steps == 3 and hud["battery"] == 2
    tx, ty = targets[0] % WIDTH, targets[0] // WIDTH
    original = Image.open(BytesIO(jpeg)).convert("RGB")
    cell = min(original.height / (HEIGHT + 2), original.width / WIDTH)
    left, top = (
        (original.width - WIDTH * cell) / 2,
        (original.height - HEIGHT * cell) / 2,
    )
    # Crop the original board without redrawing its terrain or game icons.
    gx, gy = min(sx, tx) - 3, min(sy, ty) - 2
    cw, ch = 9, 7
    crop = original.resize(
        (cw * 58, ch * 58),
        Image.Resampling.LANCZOS,
        box=(
            left + gx * cell,
            top + gy * cell,
            left + (gx + cw) * cell,
            top + (gy + ch) * cell,
        ),
    )
    screen = Image.new("RGB", (W, H), BACKGROUND)
    draw = ImageDraw.Draw(screen)
    draw.text((40, 28), "One charge short", font=TITLE, fill=TEXT)
    draw.text(
        (42, 90),
        f"Original peak picture  ·  {clock(peak['seconds'])}  ·  Floor {hud['floor']}",
        font=SMALL,
        fill=MUTED,
    )
    ox, oy = 42, 159
    screen.paste(crop, (ox, oy))
    for x, y, colour in ((sx, sy, GOLD), (tx, ty, GREEN)):
        xx, yy = ox + (x - gx) * 58, oy + (y - gy) * 58
        draw.rounded_rectangle(
            (xx + 2, yy + 2, xx + 56, yy + 56), 5, outline=colour, width=3
        )
    draw.text((603, 205), str(hud["score"]) + " points", font=TITLE, fill=TEXT)
    draw.text((605, 301), "Player  ·  2 charge left", font=MEDIUM, fill=GOLD)
    draw.text((605, 361), "Battery  ·  3 steps away", font=MEDIUM, fill=GREEN)
    draw.text(
        (605, 445), "Shortest walk on the pictured board.", font=SMALL, fill=MUTED
    )
    return screen


def render(archive, output):
    game, rows, originals, events, peak, jpeg = source_data(archive)
    pictures = {
        name: im.resize((472, 295), Image.Resampling.LANCZOS)
        for name, im in originals.items()
    }
    series = []
    for row in rows:
        hud = row.get("hud")
        if hud and (not series or hud["score"] != series[-1][1]):
            series.append((row["seconds"], hud["score"]))
    times = [t for t, _ in series]
    event_times = [e[0] for e in events]
    scale = max(100, 100 * ((peak["score"] + 99) // 100))
    final_frame = battery_frame(peak, jpeg)
    cmd = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pixel_format",
        "rgb24",
        "-video_size",
        f"{W}x{H}",
        "-framerate",
        str(FPS),
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "fast",
        "-crf",
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        for frame in range(12 * FPS):
            seconds = game["game_s"] * frame / (12 * FPS - 1)
            packet = history_frame(
                seconds, game, series, times, pictures, events, event_times, scale
            )
            proc.stdin.write(packet.tobytes())
        for _ in range(5 * FPS):
            proc.stdin.write(final_frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Could not encode the score replay")


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
