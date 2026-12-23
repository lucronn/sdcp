"""Show the ten-minute Mac recording beside the four measured Linux game clocks."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
from film import BG, DIM, TEAL, WHITE, font


def clock(seconds):
    elapsed = int(seconds)
    return f"{elapsed // 60}:{elapsed % 60:02}"


def render(folder, linux, study, output):
    rows = [json.loads(line) for line in (folder / "turns.jsonl").read_bytes().splitlines()]
    frames = [r["frame"] for r in rows]
    improvements = study["improvements"]
    confirmed = [r["confirmed_frame"] for r in improvements]
    fixed = Image.new("RGB", (1280, 720), BG)
    labels = ImageDraw.Draw(fixed)
    labels.text((26, 20), "How much of the ten-minute maze fits?", font=font(43, True), fill=WHITE)
    labels.text((28, 90), "Mac practice   ·   40× playback", font=font(24), fill=DIM)
    labels.text((814, 92), "Linux game time reached", font=font(27, True), fill=WHITE)
    labels.text((814, 131), "14-minute wall allowance per run", font=font(20), fill=DIM)
    for i, (arch, title) in enumerate((("x86_64", "x86-64"), ("aarch64", "ARM64"))):
        y = 198 + i * 184
        labels.text((814, y), title, font=font(23, True), fill=WHITE)
        for j, (profile, label, color) in enumerate((("stock", "Stock", DIM), ("mesa", "Mesa packages", TEAL))):
            row_y = y + 41 + j * 57
            duration = linux[arch]["runs"][profile]["game_s"]
            labels.text((814, row_y), label, font=font(19), fill=WHITE)
            labels.text((1248, row_y), clock(duration), font=font(20, True), fill=color, anchor="ra")
            labels.rectangle((814, row_y + 29, 1248, row_y + 35), fill="#364957")
            labels.rectangle((814, row_y + 29, 814 + round(434 * duration / 600), row_y + 35), fill=color)
    labels.text((814, 586), "Target   10:00", font=font(22), fill=WHITE)
    labels.text((28, 663), "The score comes from the Mac camera. Each Linux clock comes from its organizer.",
                font=font(20), fill=DIM)
    command = ["ffmpeg", "-y", "-v", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
               "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "19",
               "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for tick in range(151):
            frame = min(frames[-1], max(frames[0], tick * 80))
            row = rows[bisect_right(frames, frame) - 1]
            image = fixed.copy()
            with Image.open(folder / "decision-pictures" / (row["image_sha256"] + ".jpg")) as jpeg:
                image.paste(jpeg.resize((752, 470), Image.Resampling.LANCZOS), (28, 145))
            draw = ImageDraw.Draw(image)
            best = bisect_right(confirmed, row["frame"]) - 1
            score = f"Best pictured score   {improvements[best]['score']:,}" if best >= 0 else "Waiting for two score readings"
            draw.text((28, 620), score, font=font(22, True), fill=TEAL)
            draw.text((780, 620), clock(row["seconds"]), font=font(22, True), fill=WHITE, anchor="ra")
            pixels = image.tobytes()
            for _ in range(30 if tick == 150 else 1):
                encoder.stdin.write(pixels)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the maze replay")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("camera", type=Path)
    cli.add_argument("linux", type=Path)
    cli.add_argument("observed", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    render(args.camera, json.loads(args.linux.read_bytes()), json.loads(args.observed.read_bytes()), args.output)
