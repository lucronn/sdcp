"""Render the paired original pictures and pictured progress on each warehouse."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from movie import label_font, pictures, scaled
from score import photograph


@lru_cache(maxsize=256)
def state(path):
    picture = photograph(path, path.stem)
    if picture.get("won"):
        return "Win message"
    return f"{len(picture['green'])} of {len(picture['green']) + len(picture['gold'])} parked"


def render(raw, output):
    results = json.loads((HERE / "results.json").read_bytes())["boards"]
    header, label, detail = label_font(43, True), label_font(28, True), label_font(23)
    ink, quiet, bg = "#193931", "#415951", "#f5f4ec"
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
        "1280x720",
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
        "19",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as ffmpeg:
        for index, result in enumerate(results):
            streams = [
                pictures(raw / f"board-{index}-{role}")
                for role in ("installed", "trial")
            ]
            roles = ["Installed player", "Frozen crate planner"]
            title = [
                "Can the warehouse recognize a win?",
                "Can the same player solve a new warehouse?",
            ][index]
            intro = [
                "Each red dot needs a crate. Last time the game wanted six rows. This board has four crates.",
                "I picked this puzzle before opening it. Both players got the same starting picture.",
            ][index]
            win = result["trial"]["win_s"]
            stop = round(win * 20) if win is not None else min(map(max, streams))
            increment = max(1, (stop + 299) // 300)

            def panel(tick, caption):
                canvas = Image.new("RGB", (1280, 720), bg)
                draw = ImageDraw.Draw(canvas)
                draw.text((30, 20), title, font=header, fill=ink)
                draw.text((30, 83), caption, font=detail, fill=quiet)
                for i, stream in enumerate(streams):
                    x = 30 + i * 625
                    path = stream[tick]
                    draw.text((x, 142), roles[i], font=label, fill=ink)
                    draw.text(
                        (x + 593, 148),
                        state(path),
                        font=detail,
                        fill=quiet,
                        anchor="ra",
                    )
                    shot = scaled(path)
                    canvas.paste(
                        shot,
                        (x + (594 - shot.width) // 2, 200 + (449 - shot.height) // 2),
                    )
                draw.text(
                    (30, 662), f"Game clock   {tick / 20:.2f} s", font=label, fill=ink
                )
                return canvas.tobytes()

            for tick in range(1, stop, increment):
                ffmpeg.stdin.write(panel(tick, intro))
            end = (
                f"The game shows its win message at {win:.2f} seconds."
                if win is not None
                else "Both players have reached the end of their minute."
            )
            still = panel(stop, end)
            for _ in range(45):
                ffmpeg.stdin.write(still)
            if index == 1 and win is not None:
                baseline = result["installed"]
                subtitle = f"The installed player reached {baseline['best_parked']} of {baseline['crates']} goals in the full minute."
                final = panel(max(streams[0]), subtitle)
                for _ in range(50):
                    ffmpeg.stdin.write(final)
        ffmpeg.stdin.close()
        if ffmpeg.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    render(**vars(parser.parse_args()))
