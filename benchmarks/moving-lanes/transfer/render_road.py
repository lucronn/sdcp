"""Render original road and river play at the organizer's 20 Hz."""

from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2] / "four-color-memory"))
from film import font


def render(game, score, output, bridge=None):
    packets = json.loads((game / "pictures.json").read_bytes())
    camera = {
        round(t * 20): digest for packet in packets for t, digest in packet["recent"]
    }
    result = json.loads(score.read_bytes())
    middle = result["middle_bank_arrivals"][0]["frame"]
    water = [p for p in result["first_of_each_new_row"] if p["row"] >= 6]
    end = min(max(camera), water[-1]["frame"] + (4 if len(water) > 1 else 12))
    start = middle - 59
    position = {}
    if bridge:
        crossing, = json.loads(bridge.read_bytes())["crossings"]
        trace = crossing["trajectory"]
        confirmed = round(crossing["confirmed"] * 20)
        start, end = trace[0]["frame"]-6, confirmed+8
        labels = ["Starting bank", *(f"Road lane {i}" for i in range(1,5)),
                  "Middle pavement", *(f"River lane {i}" for i in range(1,6)), "Bridge opening"]
        caption = labels[0]
        for step in trace:
            if step["row"] is not None:
                caption = labels[step["row"]]
            position[step["frame"]] = caption
    title, label = font(31, True), font(21)
    ffmpeg = [
        "ffmpeg",
        "-hide_banner",
        "-loglevel",
        "error",
        "-y",
        "-f",
        "rawvideo",
        "-pix_fmt",
        "rgb24",
        "-s",
        "944x736",
        "-r",
        "20",
        "-i",
        "-",
        "-an",
        "-c:v",
        "libx264",
        "-threads",
        "1",
        "-crf",
        "18",
        "-pix_fmt",
        "yuv420p",
        "-movflags",
        "+faststart",
        str(output),
    ]
    with subprocess.Popen(ffmpeg, stdin=subprocess.PIPE) as proc:
        for tick in range(start, end + 26):
            frame = min(tick, end)
            canvas = Image.new("RGB", (944, 736), "#121a20")
            draw = ImageDraw.Draw(canvas)
            heading = (
                "Three river lanes on a fresh course"
                if len(water) == 3
                else "Across traffic and onto the river"
            )
            if bridge:
                heading = "One frog reaches the bridge"
            draw.text((44, 13), heading, font=title, fill="#f4f3eb")
            with Image.open(game / "pictures" / (camera[frame] + ".jpg")) as picture:
                canvas.paste(picture.convert("RGB").crop((8, 8, 860, 610)), (46, 70))
            caption = "Road approach"
            if frame >= middle:
                caption = "Middle pavement reached"
            if frame >= water[0]["frame"]:
                caption = "Riding the first river platform"
            if len(water) > 1:
                reached = sum(frame >= p["frame"] for p in water)
                if reached:
                    caption = f"River lane {reached} reached"
            if bridge:
                caption = position.get(frame, "Starting bank")
                if frame >= confirmed:
                    caption = "One frog home. The next frog appears."
            if tick > end:
                caption += "  ·  frame held"
            draw.text(
                (46, 686), f"{frame / 20:.2f} game seconds", font=label, fill="#e0e8e6"
            )
            draw.text((337, 686), caption, font=label, fill="#9ae7c1")
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for argument in ("game", "score", "output"):
        cli.add_argument(argument, type=Path)
    cli.add_argument("--bridge", type=Path, help="Frame-by-frame path and respawn proof")
    render(**vars(cli.parse_args()))
