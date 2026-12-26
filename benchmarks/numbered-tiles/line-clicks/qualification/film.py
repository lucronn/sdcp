"""Show both real puzzle cameras across four successive episodes without restarting either player."""

import subprocess
import sys
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
from runpy import run_path

from circuit import ROOMS, TILES, read, write
from PIL import Image, ImageDraw

BASE = run_path(str(TILES / "arrow-direction/film.py"))
FONT, BOARD = BASE["font"], BASE["board"]
PAPER, INK, DIM, GREEN = (BASE[k] for k in ("PAPER", "INK", "DIM", "GREEN"))
W, H, FPS = 1080, 660, 20
HEADINGS = {
    "room-a": (
        "Arrows move the numbered tile",
        "Both players receive the same puzzle and keyboard instructions.",
    ),
    "room-b": (
        "The arrow setting reverses",
        "Same board and same instruction. Each notebook is still running.",
    ),
    "room-c": (
        "A click can slide a whole line",
        "Game three changes the board size and supplies a pointer brief.",
    ),
    "room-d": (
        "Back to ordinary tile clicks",
        "Game four restores the original 3×3 opening and plain-click brief.",
    ),
}


def camera(root, analysis, role, room):
    folder = root / role / "games" / room
    photos = {
        round(t * 20): folder / "pictures" / (key + ".jpg")
        for p in read(folder / "pictures.json")
        for t, key in p["recent"]
    }
    moves = read(analysis / (role + "-" + room + ".json"))
    return photos, sorted(photos), moves, [m["frame"] for m in moves]


def film(root, analysis, dest, receipt):
    result = read(analysis / "results.json")
    players = result["players"]
    dest.parent.mkdir(parents=True, exist_ok=True)
    title, heading, body, small = FONT(43, True), FONT(30, True), FONT(25), FONT(21)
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
        f"{W}x{H}",
        "-r",
        str(FPS),
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-preset",
        "veryfast",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(dest),
    ]
    count = 0
    chapters = []
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as enc:
        examples = result["reversed_key_example"]
        if examples:
            cameras = [
                camera(root, analysis, "trial", r)[0] for r in ("room-a", "room-b")
            ]
            key = examples[0]["key"].removeprefix("Arrow")
            for before, hold in ((True, 24), (False, 48)):
                im = Image.new("RGB", (W, H), PAPER)
                d = ImageDraw.Draw(im)
                d.text(
                    (42, 24), f"The {key} key changes direction", font=title, fill=INK
                )
                d.text(
                    (44, 85),
                    "One notebook. Two games with the same keyboard instructions.",
                    font=body,
                    fill=DIM,
                )
                d.line((43, 132, 1037, 132), fill="#bac8bf", width=2)
                for i, (x, photos, move) in enumerate(
                    zip((77, 613), cameras, examples, strict=True), 1
                ):
                    tick = move["input_frame"] if before else move["frame"]
                    d.text((x, 151), f"Game {i}", font=heading, fill=INK)
                    im.paste(BOARD(photos[tick], 3), (x, 203))
                    delta = move["after"].index(0) - move["before"].index(0)
                    direction = {1: "right", -1: "left", 3: "down", -3: "up"}[delta]
                    label = (
                        f"Before the {key} press"
                        if before
                        else f"The gap moved {direction}"
                    )
                    d.text((x, 542), label, font=heading, fill=INK if before else GREEN)
                    d.text(
                        (x, 589),
                        f"Game clock  {tick / FPS:.2f} s",
                        font=small,
                        fill=DIM,
                    )
                for _ in range(hold):
                    enc.stdin.write(im.tobytes())
                count += hold
        for i, (room, (side, _, _, _)) in enumerate(ROOMS.items(), 1):
            sources = [
                camera(root, analysis, role, room) for role in ("selected", "trial")
            ]
            rows = [players[role]["games"][room] for role in ("selected", "trial")]
            last = round(max(row["won_s"] or 30 for row in rows) * 20)
            last = min(last, min(r[1][-1] for r in sources))
            first = max(r[1][0] for r in sources)
            chapters.append(
                {"room": room, "start_s": count / FPS, "last_game_frame": last}
            )
            wins = [
                round(row["won_s"] * FPS) for row in rows if row["won_s"] is not None
            ]
            shown = min(last, max(wins) + FPS) if wins else last
            ticks = [first] * 14 + list(range(first, shown + 1, 4)) + [last] * 23
            for tick in ticks:
                im = Image.new("RGB", (W, H), PAPER)
                d = ImageDraw.Draw(im)
                d.text((42, 24), HEADINGS[room][0], font=title, fill=INK)
                d.text((44, 85), HEADINGS[room][1], font=body, fill=DIM)
                d.line((43, 132, 1037, 132), fill="#bac8bf", width=2)
                for x, label, cam, row in zip(
                    (77, 613),
                    ("Previous download", "Fifteen trial"),
                    sources,
                    rows,
                    strict=True,
                ):
                    photos, frames, moves, move_frames = cam
                    img = photos[frames[bisect_right(frames, tick) - 1]]
                    d.text((x, 151), label, font=heading, fill=INK)
                    im.paste(BOARD(img, side), (x, 203))
                    n = bisect_right(move_frames, tick)
                    msg = f"{n} confirmed moves"
                    if n and room in ("room-a", "room-b"):
                        msg += "   ·   " + moves[n - 1]["key"].removeprefix("Arrow")
                    d.text((x, 537), msg, font=body, fill=DIM)
                    win = row["won_s"]
                    text = (
                        f"Solved at {win:.1f} s"
                        if win and tick >= round(win * 20)
                        else "Time expired"
                        if tick == last and not win
                        else "Playing"
                    )
                    d.text(
                        (x, 575),
                        text,
                        font=heading,
                        fill=GREEN if text.startswith("Solved") else INK,
                    )
                d.text(
                    (43, 629),
                    f"Game {i} of 4    ·    Organizer clock {tick / 20:.2f} s    ·    Playback 4×",
                    font=small,
                    fill=DIM,
                )
                enc.stdin.write(im.tobytes())
                count += 1
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("ffmpeg failed")
    write(
        receipt,
        {
            "sha256": sha256(dest.read_bytes()).hexdigest(),
            "width": W,
            "height": H,
            "fps": FPS,
            "frames": count,
            "chapters": chapters,
        },
    )


if __name__ == "__main__":
    film(*(Path(x).resolve() for x in sys.argv[1:]))
