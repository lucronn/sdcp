"""Render the paired organizer images with movement counts read from the board."""

import argparse
from functools import lru_cache
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw

from results import HERE, read

sys.path.insert(0, str(HERE.parent))
from movie import label_font, pictures, scaled
from score import near_point, photograph


def stream(archive, directory, result):
    directory.mkdir()
    with tarfile.open(archive / "game.tar.gz") as tar:
        tar.extractall(directory, filter="data")
    frames = pictures(directory)

    @lru_cache(maxsize=1024)
    def locate(path):
        return photograph(path, path.stem)

    counts = {}
    previous = None
    walks = pushes = 0
    for tick, path in frames.items():
        current = locate(path)
        if previous and not previous.get("won"):
            if current.get("won"):
                pushes += 1
            elif not near_point(previous["player"], current["player"]):
                if any(
                    near_point(current["player"], p)
                    for p in previous["gold"] + previous["green"]
                ):
                    pushes += 1
                else:
                    walks += 1
        counts[tick] = (walks, pushes)
        previous = current
    assert (walks, pushes) == (result["walks"], result["pushes"])
    return frames, counts


def render(path):
    boards = {
        "6": read(HERE / "demonstration.json"),
        **read(HERE / "results.json")["boards"],
    }
    font, sub, label = label_font(42, True), label_font(25), label_font(24, True)
    ink, quiet, bg = "#163631", "#466059", "#f6f5ee"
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
        "1280x720",
        "-framerate",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-crf",
        "19",
        "-preset",
        "veryfast",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(path),
    ]
    with (
        TemporaryDirectory() as temp,
        subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg,
    ):
        for number, board in boards.items():
            archive = (
                HERE.parent / "goal-check/board-1-trial"
                if number == "1"
                else HERE / f"board-{number}-installed"
            )
            streams = [
                stream(archive, Path(temp) / ("base" + number), board["installed"]),
                stream(
                    HERE / f"board-{number}-trial",
                    Path(temp) / ("trial" + number),
                    board["trial"],
                ),
            ]
            end = max(
                board[k]["win_frame"] or max(streams[i][0])
                for i, k in enumerate(("installed", "trial"))
            )
            stride = max(1, (end + 370) // 371)

            def show(tick, caption):
                canvas = Image.new("RGB", (1280, 720), bg)
                draw = ImageDraw.Draw(canvas)
                draw.text(
                    (34, 18),
                    "Same crates. Fewer trips across the room?",
                    font=font,
                    fill=ink,
                )
                draw.text((36, 83), caption, font=sub, fill=quiet)
                for i, ((frames, progress), name) in enumerate(
                    zip(streams, ("Original push order", "Walking distance included"))
                ):
                    x = 32 + i * 626
                    draw.text((x, 144), name, font=label, fill=ink)
                    shot = scaled(frames[tick])
                    canvas.paste(
                        shot,
                        (x + (590 - shot.width) // 2, 186 + (440 - shot.height) // 2),
                    )
                    w, p = progress[tick]
                    draw.text(
                        (x, 635),
                        f"{w} walking steps   ·   {p} pushes",
                        font=label,
                        fill=ink,
                    )
                draw.text(
                    (35, 685),
                    f"Game clock   {tick / 20:.2f} s",
                    font=label_font(19),
                    fill=quiet,
                )
                return canvas.tobytes()

            title = {
                "6": "I played the board with the largest predicted saving in the ten-board check.",
                "1": "Previously played warehouse",
                "2": "Fresh warehouse, opened after both players were frozen",
            }[number]
            for tick in range(1, end, stride):
                ffmpeg.stdin.write(show(tick, title))
            saved = board["seconds_saved"]
            caption = title
            if saved is not None and saved > 0:
                caption = f"{board['walks_saved']} walking steps saved. The win appeared {saved:g} seconds sooner."
            elif saved == 0:
                caption = f"Both players won the fresh warehouse in {board['trial']['win_s']:g} seconds."
            still = show(end, caption)
            for _ in range(48):
                ffmpeg.stdin.write(still)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("Movie encoding failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    render(parser.parse_args().output)
