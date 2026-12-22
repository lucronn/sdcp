"""Show the original decision pictures from two one-minute Off Line races at 3× speed."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "paired-arrows"))
from motion import field_bounds


def control_text(turn):
    if turn["tool"] == "skip":
        return "No new keys"
    if turn["tool"] == "press_key":
        return turn["params"]["key"]
    steps = turn["params"]["steps"]
    return ", ".join(
        f'{"+".join(key.removeprefix("Arrow") for key in step["keys"])} for '
        f'{step["duration_frames"]} frame{"s" if step["duration_frames"] != 1 else ""}'
        for step in steps if step["keys"] and step["duration_frames"] > 0
    ) or "Release the keys"


def render(originals, output):
    size = (1120, 680)
    fonts = HERE.parents[2] / "site/fonts"
    heading = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 33)
    label = ImageFont.truetype(str(fonts / "dm-sans-bold.ttf"), 24)
    detail = ImageFont.truetype(str(fonts / "dm-sans.ttf"), 21)
    streams = []
    for role, title, left in (("released", "Released driver", 68), ("trial", "Easier up/down moves", 605)):
        folder = originals / role
        turns = [json.loads(row) for row in (folder / "turns.jsonl").read_bytes().splitlines()]
        shots = folder / "pictures"
        bounds = field_bounds(shots / (turns[0]["image_sha256"] + ".jpg"))
        streams.append((title, left, shots, bounds, turns))
    results = json.loads((HERE / "results.json").read_bytes())
    first = results["first_different_control"]
    assert [turn["frame"] for turn in streams[0][-1]] == [turn["frame"] for turn in streams[1][-1]]
    with subprocess.Popen([
        "ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1120x680",
        "-r", "15", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "18",
        "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)
    ], stdin=subprocess.PIPE) as encoder:
        for index in range(len(streams[0][-1])):
            frame = Image.new("RGB", size, "#13232e")
            draw = ImageDraw.Draw(frame)
            draw.text((44, 22), "Staying on the scoring stripe", font=heading, fill="#f3f7fa")
            seconds = streams[0][-1][index]["seconds"]
            pause = first is not None and streams[0][-1][index]["frame"] == first["frame"]
            caption = "Same picture, first different move" if pause else "Same course    /    3× speed"
            draw.text((44, 72), f"Off Line    /    {caption}    /    {seconds:04.1f} s",
                      font=detail, fill="#b5cdd7")
            for title, left, shots, bounds, turns in streams:
                turn = turns[index]
                draw.text((left, 116), title, font=label, fill="#f3f7fa")
                with Image.open(shots / (turn["image_sha256"] + ".jpg")) as source:
                    board = source.crop(bounds).resize((446, 446), Image.Resampling.NEAREST)
                    frame.paste(board, (left, 156))
                stripe = {"green": "On the stripe", "purple": "Off the stripe"}.get(turn["race_line"], "")
                if turn["race_score"] is not None:
                    draw.text((left, 615), f'{turn["race_score"]} points    {stripe}', font=label, fill="#d4edf1")
                if pause:
                    draw.text((left, 647), control_text(turn), font=detail, fill="#ffdc91")
            pixels = frame.tobytes()
            for _ in range(46 if pause else 1):
                encoder.stdin.write(pixels)
        draw.rectangle((0, 606, size[0], size[1]), fill="#13232e")
        for role, left in (("released", 68), ("trial", 605)):
            record = results[role]
            draw.text((left, 616), f'{record["peak"]["score"]} points  ·  {record["purple"]} pictures off stripe',
                      font=detail, fill="#d4edf1")
        still = frame.tobytes()
        for _ in range(60):
            encoder.stdin.write(still)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg could not encode the comparison")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.originals, args.output)
