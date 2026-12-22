"""Cut the two ten-minute comparisons from the original pictures and verified receipts."""

import argparse
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw

from scouting_video import COLORS, DIM, FPS, HERE, INK, PAPER, SIZE, Run, font, read


ROLES = ("released", "trial")
LABELS = ("Released player", "Scouting trial")
MAPS = {"aug": "August", "nov": "November"}


def clock(tick):
    seconds = tick // 20
    return f"{seconds // 60}:{seconds % 60:02d}"


def picture_pair(month, runs, tick, *, last=False):
    card = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(card)
    pen.text((34, 20), "Does the early generator pay off?", font=font(43, True), fill=INK)
    caption = "Last scheduled picture" if last else "60× game speed"
    stamp = f"{tick // 1200}:{tick % 1200 / 20:04.1f}" if last else clock(tick)
    pen.text((36, 86), f"{month} map   /   {caption}", font=font(24), fill=DIM)
    pen.text((1244, 86), f"Game clock   {stamp}", font=font(24, True), anchor="ra", fill=INK)
    for i, run in enumerate(runs):
        x = 36 + i * 624
        pen.text((x, 148), LABELS[i], font=font(30, True), fill=COLORS[i])
        if tick in run.frames:
            with run.picture(tick) as picture:
                field = picture.resize((582, 328), Image.Resampling.LANCZOS)
            card.paste(field, (x, 202))
        else:
            pen.text((x + 291, 366), "No camera frame delivered", font=font(24), anchor="mm", fill=DIM)
        digs = bisect_right(run.result["dig_frames"], tick)
        buildings = sum(p["observed_frame"] <= tick for p in run.result["purchases"])
        pen.text((x, 558), f"Blocks dug     {digs}", font=font(30, True), fill=INK)
        pen.text((x, 617), f"Buildings paid for     {buildings}", font=font(25), fill=DIM)
    return card


def interruption(month, label, run):
    delivery = run.result["delivery"]
    missing = delivery["unavailable_camera_frames"]
    first = min(missing)
    left = max((t for t in run.frames if t < first), default=None)
    right = min((t for t in run.frames if t > first), default=None)
    card = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(card)
    pen.text((36, 28), f"{month} had a gap in the camera record", font=font(42, True), fill=INK)
    pen.text((38, 96), f"{label}   /   {len(missing)} pictures missing across the game",
             font=font(26), fill=DIM)
    for x, tick, heading in ((36, left, "Before the first gap"), (660, right, "After the first gap")):
        if tick is None:
            pen.text((x, 160), "Outside the recording", font=font(25), fill=DIM)
            continue
        pen.text((x, 156), f"{heading}    {tick / 20:.2f} s", font=font(25, True), fill=INK)
        with run.picture(tick) as picture:
            card.paste(picture.resize((582, 328), Image.Resampling.LANCZOS), (x, 207))
    pen.text((38, 575), f'{run.result["turns"]:,} of {delivery["scheduled_turns"]:,} scheduled replies.',
             font=font(30, True), fill=INK)
    pen.text((38, 637), "A missing picture ends the current stretch of verified battle time.", font=font(23), fill=DIM)
    return card


def totals(pairs):
    card = Image.new("RGB", SIZE, PAPER)
    pen = ImageDraw.Draw(card)
    pen.text((36, 26), "After ten minutes on each map", font=font(43, True), fill=INK)
    columns = (42, 472, 691, 978)
    for x, text in zip(columns, ("Game", "Blocks dug", "Buildings paid for", "Longest battle"), strict=True):
        pen.text((x, 141), text, font=font(24, True), fill=DIM)
    y = 215
    for name, pair in pairs.items():
        for i, role in enumerate(ROLES):
            run = pair[role]
            values = (f"{MAPS[name]}   /   {LABELS[i]}", str(run["excavations"]),
                      str(len(run["purchases"])), f'{run["survival_s"]:.1f} s')
            for x, value in zip(columns, values, strict=True):
                pen.text((x, y), value, font=font(29), fill=COLORS[i])
            y += 72
        y += 25
    pen.text((42, 625), "Battle time is the longest continuous stretch confirmed on screen.", font=font(24), fill=DIM)
    return card


def render(root, output):
    scores = read(HERE / "full-results.json")
    assert scores["game_seconds"] == 600
    command = ["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-f", "rawvideo",
               "-pix_fmt", "rgb24", "-s", "1280x720", "-r", str(FPS), "-i", "-", "-an",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "18", "-pix_fmt", "yuv420p",
               "-movflags", "+faststart", str(output)]
    cues = {}
    frames = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for name, pair in scores["pairs"].items():
            runs = [Run(root / f"full-{name}-{role}", pair[role]) for role in ROLES]
            last = 11996
            cues[name] = frames / FPS
            for tick in range(4, last, 120):
                encoder.stdin.write(picture_pair(MAPS[name], runs, tick).tobytes())
                frames += 1
            cues[f"{name}_finish"] = frames / FPS
            last_image = picture_pair(MAPS[name], runs, last, last=True).tobytes()
            for _ in range(28):
                encoder.stdin.write(last_image)
                frames += 1
            for role, label, run in zip(ROLES, LABELS, runs, strict=True):
                if run.result["delivery"]["unavailable_camera_frames"]:
                    cues[f"{name}_{role}_gap"] = frames / FPS
                    card = interruption(MAPS[name], label, run).tobytes()
                    for _ in range(40):
                        encoder.stdin.write(card)
                        frames += 1
        cues["totals"] = frames / FPS
        summary = totals(scores["pairs"]).tobytes()
        for _ in range(65):
            encoder.stdin.write(summary)
            frames += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The video encoder failed")
    receipt = {"seconds": frames / FPS, "cues": cues, "game_speed": 60}
    output.with_suffix(".json").write_text(json.dumps(receipt, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("originals", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    render(args.originals, args.output)
