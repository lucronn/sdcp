"""Render the registered wide-board pair from the saved organizer pictures."""

from bisect import bisect_right
from functools import lru_cache
from io import BytesIO
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont
from audit import HERE, board, contents


def panel(role, results, directory=HERE, *, archive=None, viewport=(800, 600)):
    files = contents(
        archive if archive is not None else directory / f"{role}-wide.tar.xz"
    )
    ticks = {
        round(t * 20): key
        for p in json.loads(files["pictures.json"])
        for t, key in p["recent"]
    }
    events = [e["confirmed_frame"] for e in results[role]["confirmed_pickups"]]

    @lru_cache(maxsize=16)
    def load(key):
        jpeg = files["pictures/" + key + ".jpg"]
        cells, _ = board(jpeg, viewport)
        x, y = (viewport[0] - 400) // 2, (viewport[1] - 400) // 2
        with Image.open(BytesIO(jpeg)) as im:
            crop = im.crop((x, y, x + 400, y + 400)).convert("RGB")
        return crop, len(cells)

    return ticks, events, load


def encode(destination, frames, *, size=(840, 524)):
    command = [
        "ffmpeg",
        "-nostdin",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        f"{size[0]}x{size[1]}",
        "-r",
        "20",
        "-i",
        "pipe:0",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "2",
        "-preset",
        "veryfast",
        "-crf",
        "17",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(destination),
    ]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ff:
        for frame in frames:
            ff.stdin.write(frame.tobytes())
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("FFmpeg failed.")


def render():
    results = json.loads((HERE / "paired.json").read_bytes())["wide"]
    event = json.loads((HERE / "changes.json").read_bytes())["wide"][
        "first_move_difference"
    ]
    if event is None:
        raise ValueError("No changed wide-board decision")
    roles = ("control", "trial")
    panels = [panel(role, results) for role in roles]
    heading = ImageFont.load_default(size=22)
    face = ImageFont.load_default(size=18)
    background = Image.new("RGB", (840, 524), "#182027")
    for title, x in (("Previously selected player", 12), ("Trial player", 426)):
        ImageDraw.Draw(background).text((x, 46), title, font=face, fill="white")

    def draw(tick, label):
        frame = background.copy()
        pen = ImageDraw.Draw(frame)
        pen.text((12, 10), label, font=heading, fill="white")
        seconds = tick / 20
        pen.text(
            (738, 12),
            f"{int(seconds // 60)}:{seconds % 60:05.2f}",
            font=face,
            fill="#d5e1de",
        )
        for x, (ticks, events, photo) in zip((12, 426), panels, strict=True):
            key = ticks.get(tick)
            if key is None:
                pen.text((x + 76, 260), "No picture received", font=face, fill="white")
                continue
            game, length = photo(key)
            frame.paste(game, (x, 74))
            pen.text(
                (x, 489),
                f"Food  {bisect_right(events, tick)}     Visible length  {length}",
                font=face,
                fill="white",
            )
        return frame

    for name, label, frames in (
        (
            "first-turn",
            "The first different decision  /  real time",
            range(max(1, event - 120), event + 161),
        ),
        (
            "ten-minutes",
            "Ten minutes on the same board  /  10× replay",
            range(1, max(max(k) for k, _, _ in panels) + 1, 10),
        ),
    ):
        encode(HERE / (name + ".mp4"), (draw(tick, label) for tick in frames))
    changes = json.loads((HERE / "changes.json").read_bytes())["wide"][
        "first_changed_move"
    ]
    sheet = Image.new("RGB", (956, 600), "#182027")
    pen = ImageDraw.Draw(sheet)
    pen.text(
        (16, 10),
        "Three pictures across the first different turn",
        font=heading,
        fill="white",
    )
    for column, (offset, moment) in enumerate(
        ((0, "Food reached"), (8, "Turn takes effect"), (12, "One move later"))
    ):
        x = 170 + column * 260
        tick = event + offset
        pen.text((x, 49), f"{tick / 20:.1f}s   {moment}", font=face, fill="#e6d6ae")
        for row, (role, (ticks, _, photo)) in enumerate(
            zip(roles, panels, strict=True)
        ):
            y = 80 + row * 260
            game, length = photo(ticks[tick])
            reading = next(r for r in changes[role]["pictures"] if r["frame"] == tick)
            assert reading["visible_length"] == length
            if reading["new_head"]:
                col, line = reading["new_head"]
                game = game.copy()
                ImageDraw.Draw(game).rectangle(
                    (16 * col - 2, 16 * line - 2, 16 * col + 17, 16 * line + 17),
                    outline="#ffd885",
                    width=3,
                )
            sheet.paste(game.resize((224, 224), Image.Resampling.NEAREST), (x, y))
            unit = "square" if length == 1 else "squares"
            pen.text((x, y + 226), f"{length} visible {unit}", font=face, fill="white")
    for y, label, action in (
        (145, "Previous player", "Waited"),
        (405, "Trial player", "Pressed Right"),
    ):
        pen.text((16, y), label, font=face, fill="white")
        pen.text((16, y + 30), action, font=face, fill="#e6d6ae")
    sheet.save(HERE / "three-moves.png")
    subprocess.run(
        [
            "ffmpeg",
            "-nostdin",
            "-hide_banner",
            "-loglevel",
            "error",
            "-y",
            "-ss",
            "3",
            "-t",
            "7.2",
            "-i",
            str(HERE / "first-turn.mp4"),
            "-filter_complex",
            "fps=10,scale=630:-2:flags=lanczos,split[a][b];[a]palettegen=max_colors=96[p];[b][p]paletteuse=dither=none",
            "-loop",
            "0",
            str(HERE / "first-turn.gif"),
        ],
        check=True,
    )


if __name__ == "__main__":
    render()
