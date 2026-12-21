"""Show the first difference in verified rows, the end of each pair and the original counters."""

from functools import lru_cache
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from audit import CASES, Episode, HERE, ROLES, game_folder, read

FONTS = HERE.parents[3] / "site/fonts"
NAMES = {"single": "Current piece", "preview": "Current and next piece"}
BOARDS = {
    "known": "Original board",
    "fresh-a": "Fresh board A",
    "fresh-b": "Fresh board B",
}
BG, TEXT, MUTED, GOLD = "#152330", "#f6f9fc", "#b9cadd", "#ffdd91"


def font(file, size):
    return ImageFont.truetype(str(FONTS / file), size)


def episode(board, role):
    digest = read(HERE / "notebooks.json")[role]
    return Episode(game_folder(board, role), digest, seconds=CASES[board][-1])


def final_screens(destination):
    img = Image.new("RGB", (1140, 545), BG)
    draw = ImageDraw.Draw(img)
    title = font("dm-sans-bold.ttf", 35)
    label = font("dm-sans-bold.ttf", 19)
    draw.text((24, 18), "What the games displayed at the end", font=title, fill=TEXT)
    for i, caption in enumerate(
        ("Current piece", "Current + timing", "Preview", "Preview + timing")
    ):
        draw.text((204 + i * 232, 78), caption, font=label, fill=GOLD)
    for j, board in enumerate(BOARDS):
        for i, role in enumerate(ROLES):
            game = episode(board, role)
            tick = max(game.by_frame)
            with Image.open(BytesIO(game.images[game.by_frame[tick]])) as im:
                center = im.width // 2
                hud = im.crop((center - 252, 275, center - 29, 385)).convert("RGB")
            left, top = 201 + i * 232, 115 + j * 139
            img.paste(hud, (left, top))
            if i == 0:
                draw.text((24, top + 16), BOARDS[board], font=label, fill=TEXT)
                draw.text(
                    (24, top + 48), f"{tick / 20:.1f} seconds", font=label, fill=MUTED
                )
    img.save(destination)


def excerpts(games, final):
    clears = [
        {e["frame"]: e["lines"] for e in game["locks"] if e["lines"]} for game in games
    ]
    events = sorted(clears[0].keys() | clears[1].keys())
    gap = next((f for f in events if clears[0].get(f, 0) != clears[1].get(f, 0)), None)
    pivot = gap or next(iter(events), 2)
    start = max(2, (pivot - 80) // 2 * 2)
    last = final - 198
    if start + 200 > last:
        yield from (
            (tick, "Final 20 game seconds") for tick in range(last - 200, final + 1, 2)
        )
        return
    label = (
        "First difference in verified rows"
        if gap
        else "First clear"
        if events
        else "Opening"
    )
    yield from ((tick, label) for tick in range(start, start + 200, 2))
    yield from ((tick, "Final ten game seconds") for tick in range(last, final + 1, 2))


def film(destination):
    scores = read(HERE / "results.json")["games"]
    head, sub = font("dm-sans-bold.ttf", 39), font("dm-sans.ttf", 23)
    label = font("dm-sans-bold.ttf", 28)
    command = [
        "ffmpeg",
        "-v",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "1120x720",
        "-r",
        "20",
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
        str(destination),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as enc:
        for board in ("fresh-a", "fresh-b"):
            for parent in ("single", "preview"):
                roles = (parent, parent + "-timed")
                runs = [episode(board, role) for role in roles]
                base = Image.new("RGB", (1120, 720), BG)
                draw = ImageDraw.Draw(base)
                draw.text(
                    (32, 17),
                    f"{BOARDS[board]}  /  {NAMES[parent]}",
                    font=head,
                    fill=TEXT,
                )
                for left, name in (
                    (32, "Original controls"),
                    (583, "Wait for the last shift"),
                ):
                    draw.text((left, 119), name, font=label, fill=GOLD)

                @lru_cache(maxsize=12)
                def image(i, key):
                    with Image.open(BytesIO(runs[i].images[key])) as im:
                        center = im.width // 2
                        crop = im.crop((center - 274, 60, center + 298, 676))
                        return crop.resize(
                            (418, 450), Image.Resampling.LANCZOS
                        ).convert("RGB")

                paired = [scores[f"{board}-{role}"] for role in roles]
                for tick, caption in excerpts(paired, 1796):
                    img = base.copy()
                    draw = ImageDraw.Draw(img)
                    draw.text(
                        (34, 76), caption + "   ·   2× playback", font=sub, fill=MUTED
                    )
                    draw.text(
                        (1088, 77),
                        f"{tick / 20:.1f} s",
                        font=sub,
                        fill=MUTED,
                        anchor="ra",
                    )
                    for i, (run, role) in enumerate(zip(runs, roles, strict=True)):
                        left = 32 + i * 551
                        key = run.by_frame.get(tick)
                        if key:
                            img.paste(image(i, key), (left + 42, 166))
                        else:
                            draw.text(
                                (left + 30, 344),
                                "No picture recorded",
                                font=sub,
                                fill=TEXT,
                            )
                        events = scores[f"{board}-{role}"]
                        rows = sum(
                            e["lines"] for e in events["locks"] if e["frame"] <= tick
                        )
                        draw.text(
                            (left + 42, 637),
                            f"{rows} verified {'row' if rows == 1 else 'rows'}",
                            font=label,
                            fill=TEXT,
                        )
                    enc.stdin.write(img.tobytes())
                image.cache_clear()
        enc.stdin.close()
        if enc.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    dest = Path(sys.argv[1])
    film(dest)
    final_screens(dest.with_name("final-counters.png"))
