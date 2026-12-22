"""Show the recorded July race, the printed digits and both readers' actual output."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
BG, PANEL, WHITE, MUTED = "#15243a", "#20344d", "#f4f5ef", "#bfccda"


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def render(race, output):
    from agent import track_image
    from race_score import RaceScores, read_race_score

    labels = json.loads((HERE / "july.json").read_bytes())
    turns = [json.loads(line) for line in (race / "turns.jsonl").read_bytes().splitlines()]
    title, name, detail, big = font(40, True), font(26, True), font(22), font(54, True)
    prior, updated = RaceScores(), RaceScores()
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
           "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-preset", "veryfast", "-crf", "17",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as video:
        for turn, truth in zip(turns, labels["scores"], strict=True):
            frame, key = turn["frame"], turn["image_sha256"]
            photo = race / "pictures" / (key + ".jpg")
            jpeg = photo.read_bytes()
            assert sha256(jpeg).hexdigest() == key
            with Image.open(photo) as original:
                road = original.crop((64, 64, 576, 576)).resize((512, 512))
                digits = original.crop((81, 78, 164, 113)).resize((332, 140), Image.Resampling.NEAREST)
            screen, number = read_race_score(track_image(jpeg))
            assert screen == turn["race_screen"] and (screen == "menu" or truth == number)
            old = turn["race_score"]
            prior.observe(frame, screen, old)
            updated.observe(frame, screen, number)
            canvas = Image.new("RGB", (1280, 720), BG)
            draw = ImageDraw.Draw(canvas)
            draw.text((40, 20), "Reading the racing scoreboard", font=title, fill=WHITE)
            draw.text((40, 79), f"Original Linux race  ·  {turn['seconds']:.1f} game seconds", font=detail, fill=MUTED)
            canvas.paste(road, (40, 128))
            draw.rounded_rectangle((584, 128, 1240, 640), radius=15, fill=PANEL)
            draw.text((616, 152), "Printed on the game screen", font=name, fill=WHITE)
            if screen == "racing":
                canvas.paste(digits, (616, 205))
            else:
                draw.text((616, 240), "Start screen", font=name, fill=MUTED)
            for x, label, reading in ((616, "Previous reader", old), (925, "Updated reader", number)):
                draw.text((x, 386), label, font=name, fill=WHITE)
                text = str(reading) if reading is not None else "Unread"
                draw.text((x, 435), text, font=big if reading is not None else name,
                          fill="#f7d18d" if x==616 else "#a2edcb")
            if frame == 204:
                draw.text((616, 548), "The old reader mistook a 5 for a 6.", font=detail, fill=WHITE)
            if frame == 596:
                assert prior.summary()["ongoing_score"] == 119 and updated.summary()["ongoing_score"] == 169
                draw.text((616, 542), "The old reader last confirmed 119 at 21.6 s.", font=detail, fill=WHITE)
                draw.text((616, 581), "The final picture shows 169.", font=detail, fill=WHITE)
            draw.text((40, 662), "Off Line  ·  The same decision picture goes to both score readers.", font=detail, fill=MUTED)
            repeats = 13 if frame == 204 else 40 if frame == 596 else 1
            raw = canvas.tobytes()
            for _ in range(repeats):
                video.stdin.write(raw)
        video.stdin.close()
        if video.wait():
            raise RuntimeError("Could not encode the scoreboard replay")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("july", type=Path)
    cli.add_argument("practice_source", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    render(args.july, args.output)
