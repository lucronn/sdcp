"""Draw the two recorded routes over their shared opening picture, followed by the original peak screens."""

import json
import subprocess
import sys
from bisect import bisect_right
from io import BytesIO
from pathlib import Path
from runpy import run_path

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
VERIFY = run_path(str(HERE / "compare.py"))
FONTS = HERE.parents[3] / "site/fonts"
NAVY, PALE, MUTED = "#11242b", "#fcf8e9", "#bed2cd"
GOLD, GREEN = "#f2c166", "#89e0bd"
W, H, FPS = 1120, 656, 15
BOARD_W, BOARD_H = 510, 340
FLOOR = 8


def font(size, bold=False):
    return ImageFont.truetype(
        str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


LARGE, HEADER, BODY, SMALL = font(40, True), font(29, True), font(23), font(19)


def period(rows, visit):
    result = []
    for frame, row in rows.items():
        if not visit["entry_frame"] <= frame < visit["next_entry_frame"]:
            continue
        cells = row.get("maze_tiles") or ""
        hud = row.get("hud") or {}
        if len(cells) == 600 and cells.count("@") == 1 and hud.get("floor") == FLOOR:
            result.append(
                (row["seconds"], cells.index("@"), hud["battery"], hud["nutrients"])
            )
    assert result and result[0][0] == rows[visit["entry_frame"]]["seconds"]
    end = rows[visit["next_entry_frame"]]
    return {
        "points": result,
        "times": [o[0] for o in result],
        "finish_s": end["seconds"],
        "finish_hud": end["hud"],
    }


def board_background(jpeg):
    original = Image.open(BytesIO(jpeg)).convert("RGB")
    cell = min(original.height / 22, original.width / 30)
    left, top = (original.width - 30 * cell) / 2, (original.height - 20 * cell) / 2
    return original.resize(
        (BOARD_W, BOARD_H),
        Image.Resampling.LANCZOS,
        box=(left, top, left + 30 * cell, top + 20 * cell),
    )


def point(position, x, y):
    return (
        x + (position % 30 + 0.5) * BOARD_W / 30,
        y + (position // 30 + 0.5) * BOARD_H / 20,
    )


def panel(screen, board, game, second, x, title, color):
    draw = ImageDraw.Draw(screen)
    draw.text((x, 137), title, font=HEADER, fill=color)
    y = 191
    screen.paste(board, (x, y))
    index = bisect_right(game["times"], second)
    previous = None
    for _, pos, charge, food in game["points"][:index]:
        xy = point(pos, x, y)
        if (
            previous is not None
            and pos != previous
            and abs(pos // 30 - previous // 30) + abs(pos % 30 - previous % 30) == 1
        ):
            draw.line((point(previous, x, y), xy), fill=color, width=4)
        previous = pos
    if index:
        cx, cy = point(previous, x, y)
        draw.ellipse(
            (cx - 6, cy - 6, cx + 6, cy + 6), fill=color, outline=NAVY, width=2
        )
        label = f"Floor 8   ·   {charge} charge   ·   {food} food"
        if second >= game["finish_s"]:
            hud = game["finish_hud"]
            label = (
                f"Floor 9   ·   {hud['battery']} charge   ·   {hud['nutrients']} food"
            )
        draw.text((x, 557), label, font=BODY, fill=PALE)
    elapsed = min(second, game["finish_s"]) - game["times"][0]
    draw.text(
        (x, 601),
        f"{max(0, elapsed):.1f} s since entering this room",
        font=SMALL,
        fill=MUTED,
    )


def routes(board, games, t):
    image = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(image)
    draw.text((34, 24), "Two routes through the same maze room", font=LARGE, fill=PALE)
    draw.text(
        (36, 82),
        "Recorded positions on the shared opening picture   ·   April 17 practice",
        font=BODY,
        fill=MUTED,
    )
    panel(image, board, games[0], t, 34, "Installed player", GOLD)
    panel(image, board, games[1], t, 576, "Retry candidate", GREEN)
    return image


def scores(games):
    image = Image.new("RGB", (W, H), NAVY)
    draw = ImageDraw.Draw(image)
    draw.text((34, 24), "Best score in ten minutes", font=LARGE, fill=PALE)
    draw.text(
        (36, 82),
        "Original peak pictures from both local organizer runs",
        font=BODY,
        fill=MUTED,
    )
    for game, x, title, color in zip(
        games,
        (34, 576),
        ("Installed player", "Retry candidate"),
        (GOLD, GREEN),
        strict=True,
    ):
        peak = game[0]["peak"]
        pic = (
            Image.open(BytesIO(game[2]["best.jpg"]))
            .convert("RGB")
            .resize((510, 319), Image.Resampling.LANCZOS)
        )
        draw.text((x, 137), title, font=HEADER, fill=color)
        image.paste(pic, (x, 193))
        draw.text((x, 540), f"{peak['score']:,} points", font=LARGE, fill=color)
        draw.text(
            (x, 608),
            f"Floor {peak['floor']}   ·   {peak['nutrients']} food   ·   {peak['seconds']:.1f} s",
            font=SMALL,
            fill=PALE,
        )
    return image


def render(output):
    reports = json.loads((HERE / "april.json").read_bytes())
    assert reports["changed_at_registered_opening"]
    games = [VERIFY["load_game"]("april", r) for r in ("parent", "candidate")]
    frame = reports["first_changed_picture"]["frame"]
    runs = []
    for role, game in zip(("parent", "candidate"), games, strict=True):
        (visit,) = [
            v for v in reports["floor_eight"][role] if v["entry_frame"] == frame
        ]
        runs.append(period(game[1], visit))
    board = board_background(games[1][2][f"fork-{frame}.jpg"])
    start = runs[0]["times"][0]
    end = max(r["finish_s"] for r in runs)
    final = scores(games)
    command = [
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
        "-crf",
        "19",
        "-preset",
        "fast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as process:
        for i in range(12 * FPS):
            process.stdin.write(
                routes(
                    board, runs, start + (end - start) * i / (12 * FPS - 1)
                ).tobytes()
            )
        for _ in range(2 * FPS):
            process.stdin.write(routes(board, runs, end).tobytes())
        for _ in range(4 * FPS):
            process.stdin.write(final.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("Unable to encode practice comparison")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
