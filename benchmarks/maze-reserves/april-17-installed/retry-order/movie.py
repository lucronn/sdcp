"""Render the shared restart, both attempt histories and original peak pictures."""

import argparse
from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
VERIFY = run_path(str(HERE / "verify.py"))
FONT = HERE.parents[3] / "site/fonts"
BG, FG, QUIET = "#122629", "#faf3dc", "#bed1c8"
GOLD, MINT = "#ffcb6a", "#82ddbb"
W, H, FPS = 1120, 656, 15


def font(size, bold=False):
    return ImageFont.truetype(
        str(FONT / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size
    )


TITLE, HEAD, BODY, SMALL = font(39, True), font(29, True), font(22), font(18)


def fitted(jpeg, width, height):
    image = Image.open(BytesIO(jpeg)).convert("RGB")
    image.thumbnail((width, height), Image.Resampling.LANCZOS)
    return image


def plate(title, subtitle):
    image = Image.new("RGB", (W, H), BG)
    draw = ImageDraw.Draw(image)
    draw.text((34, 24), title, font=TITLE, fill=FG)
    draw.text((36, 82), subtitle, font=BODY, fill=QUIET)
    return image, draw


def clock(s):
    minute, second = divmod(int(s), 60)
    return f"{minute}:{second:02d}"


def intro(result, trial):
    opening = result["first_picture"]
    intro, draw = plate(
        "One retry, two choices",
        "The first three attempts used the same pictures and controls.",
    )
    frame = opening["frame"]
    shot = fitted(trial[2][f"fork-{frame}.jpg"], 540, 342)
    intro.paste(shot, (35, 152))
    cells = trial[1][frame]["maze_tiles"]
    player = cells.index("@")
    tile = min(shot.height / 22, shot.width / 30)
    cx = 35 + (shot.width - tile * 30) / 2 + (player % 30 + 0.5) * tile
    cy = 152 + (shot.height - tile * 20) / 2 + (player // 30 + 0.5) * tile
    fork = result["differences"]["first_changed_reply_on_shared_picture"]
    for key, color in ((fork["parent_key"], GOLD), (fork["trial_key"], MINT)):
        dx, dy = {"ArrowUp": (0, -1), "ArrowRight": (1, 0)}[key]
        x, y = cx + 1.6 * tile * dx, cy + 1.6 * tile * dy
        draw.line((cx, cy, x, y), fill=color, width=4)
        draw.polygon(
            (
                (x, y),
                (x - 8 * dx + 5 * dy, y - 8 * dy - 5 * dx),
                (x - 8 * dx - 5 * dy, y - 8 * dy + 5 * dx),
            ),
            fill=color,
        )
    draw.ellipse((cx - 3, cy - 3, cx + 3, cy + 3), fill=FG)
    draw.text(
        (35, 511), f"Shared game picture at {clock(frame / 20)}", font=SMALL, fill=QUIET
    )
    draw.text((35, 548), "Right · installed", font=BODY, fill=GOLD)
    draw.text((241, 548), "Up · trial", font=BODY, fill=MINT)
    scores = result["parent_attempts"][:3]
    draw.text((607, 150), "Previous attempts", font=HEAD, fill=FG)
    for k, a in enumerate(scores):
        draw.text(
            (609, 211 + 42 * k),
            f"Attempt {a['ordinal']}     {a['score']} points",
            font=BODY,
            fill=QUIET,
        )
    draw.text((607, 370), "Installed player", font=HEAD, fill=GOLD)
    draw.text((609, 416), "Try a new chase distance.", font=BODY, fill=FG)
    draw.text((607, 481), "Retry trial", font=HEAD, fill=MINT)
    draw.multiline_text(
        (609, 527),
        "Keep the highest-scoring chase.\nTry it with battery-aware routes.",
        font=BODY,
        fill=FG,
        spacing=3,
    )
    return intro


def history(game):
    times, running, peak = [], [], 0
    for r in game[1].values():
        hud = r.get("hud") or {}
        if "score" in hud:
            peak = max(peak, hud["score"])
        times.append(r["seconds"])
        running.append(peak)
    practice = json.loads(game[2]["practice.json"])
    events = []
    for a in practice["maze_attempts"]:
        for tag in ("opening", "peak", "depletion"):
            point = a[tag]
            if point:
                shot = fitted(game[2][point["image"]], 510, 319)
                events.append((point["frame"] / 20, a["ordinal"], shot))
    events.sort(key=lambda v: v[0])
    return times, running, events, [e[0] for e in events]


def during(histories, t):
    image, draw = plate(
        "How the rest of the game played out",
        f"April 17 practice   ·   game clock {clock(t)} of 10:00",
    )
    for x, title, color, h in zip(
        (35, 576),
        ("Installed player", "Retry trial"),
        (GOLD, MINT),
        histories,
        strict=True,
    ):
        times, scores, events, when = h
        pts = scores[max(0, bisect_right(times, t) - 1)]
        at, attempt, shot = events[max(0, bisect_right(when, t) - 1)]
        draw.text((x, 140), title, font=HEAD, fill=color)
        image.paste(shot, (x, 193))
        draw.text((x, 528), f"Best so far   {pts:,}", font=HEAD, fill=FG)
        draw.text(
            (x, 584),
            f"Saved picture at {clock(at)}   ·   attempt {attempt}",
            font=SMALL,
            fill=QUIET,
        )
    return image


def final(games, times):
    subtitle = "Original peak pictures from the two organizer runs on Mac"
    if (
        times["candidate"]
        and times["candidate"]["seconds"] < times["parent"]["seconds"]
    ):
        lead = times["parent"]["seconds"] - times["candidate"]["seconds"]
        subtitle = f"The retry trial reached {times['threshold']:,} points {lead:.1f} seconds earlier."
    image, draw = plate("Best score in ten minutes", subtitle)
    for x, title, color, g in zip(
        (35, 576), ("Installed player", "Retry trial"), (GOLD, MINT), games, strict=True
    ):
        peak = g[0]["peak"]
        draw.text((x, 137), title, font=HEAD, fill=color)
        shot = fitted(g[2]["best.jpg"], 510, 319)
        image.paste(shot, (x, 190))
        draw.text((x, 525), f"{peak['score']:,} points", font=TITLE, fill=color)
        draw.text(
            (x, 593),
            f"Floor {peak['floor']}   ·   {peak['nutrients']} food   ·   {clock(peak['seconds'])}",
            font=BODY,
            fill=FG,
        )
    return image


def render(path):
    result = json.loads((HERE / "april.json").read_bytes())
    games = [VERIFY["load_game"]("april", k) for k in ("parent", "candidate")]
    start = result["first_picture"]["frame"] / 20
    opening = intro(result, games[1])
    streams = [history(g) for g in games]
    ending = final(games, result["first_to_installed_high"])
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
        str(path),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for i in range(18 * FPS):
            if i < 5 * FPS:
                shot = opening
            elif i < 14 * FPS:
                elapsed = (i - 5 * FPS) / (9 * FPS - 1)
                shot = during(streams, start + (600 - start) * elapsed)
            else:
                shot = ending
            encoder.stdin.write(shot.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Unable to encode practice comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
