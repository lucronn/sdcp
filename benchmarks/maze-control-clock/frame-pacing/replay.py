"""Play two Linux practice cameras alongside the measured browser and participant clocks."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from measure import HERE, read
sys.path.insert(0, str(HERE.parent))
from film import BG, DIM, TEAL, WHITE, font, shots

SIZE = (1280, 720)
FPS = 15
GAMES = (("asteroid_capitalist", "Asteroid Capitalist"), ("blarglike", "Blarglike"))


@lru_cache(maxsize=16)
def photo(path):
    with Image.open(path) as image:
        frame = image.convert("RGB")
        frame.thumbnail((592, 375), Image.Resampling.LANCZOS)
        return frame


def render(raw, output):
    report = read(raw / "results.json")
    command = ["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
               "-s","1280x720","-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast",
               "-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    chapters = {}
    count = 0
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for game, title in GAMES:
            pair = report["games"][game]["A"]
            streams = [shots(raw / f"{game}-{role}-A") for role in ("stock","trial")]
            # Stop once both games have reached twelve seconds at their measured wall times.
            ends = [next(t for r,t in zip(rows,times) if r["seconds"] >= 12) for rows,times in streams]
            wall_end = max(ends)
            chapters[game] = count / FPS
            for tick in range(round(6.5 * FPS)):
                wall = wall_end * tick / (round(6.5 * FPS) - 1)
                slide = Image.new("RGB", SIZE, BG)
                pen = ImageDraw.Draw(slide)
                pen.text((32,24), title, fill=WHITE, font=font(41,True))
                pen.text((34,80), "First pair on x86-64 Ubuntu. Both cameras replay on the same wall clock.",
                         fill=DIM, font=font(22))
                for x, role, name, (rows,times) in zip((32,656),("stock","trial"),
                        ("Stock Chromium", "Frame-rate limit switched off"),streams):
                    current = rows[max(0, bisect_right(times, wall)-1)]
                    image = photo(raw / "pictures" / (current["image"]+".jpg"))
                    pen.text((x,143), name, fill=WHITE if role == "stock" else TEAL, font=font(26,True))
                    slide.paste(image, (x + (592-image.width)//2, 188+(375-image.height)//2))
                    pen.text((x,574), f"Game clock   {current['seconds']:.1f} s", fill=WHITE, font=font(25,True))
                    total = pair["arms"][role]["episode_wall_s"]
                    pen.text((x,615), f"Whole 30-second game   {total:.1f} wall seconds", fill=DIM, font=font(21))
                pen.text((32,674), f"{wall:.1f} real seconds since each first decision picture.",
                         fill=TEAL,font=font(22))
                encoder.stdin.write(slide.tobytes())
                count += 1
        chapters["picture_wait"] = count / FPS
        slide = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(slide)
        pen.text((40,46), "How long did pictures take?", fill=WHITE, font=font(48,True))
        pen.text((42,121), "30 game seconds on stock x86-64 Ubuntu. First run of each game.",
                 fill=DIM, font=font(26))
        for i, (game, title) in enumerate(reversed(GAMES)):
            stock = report["games"][game]["A"]["arms"]["stock"]
            wall = stock["episode_wall_s"]
            wait = stock["frame_timing"]["wait_for_picture_s"]
            y = 233 + 180*i
            pen.text((43,y), title, fill=WHITE, font=font(32,True))
            pen.text((1235,y), f"{wait:.1f} of {wall:.1f} seconds waiting for pictures",
                     anchor="ra", fill=TEAL, font=font(30,True))
            pen.rectangle((43,y+63,1235,y+94),fill="#354957")
            pen.rectangle((43,y+63,43+round(1192*wait/wall),y+94),fill=TEAL)
        pen.text((43,626), "Measured from the end of each game update until Chromium supplied its picture.",
                 fill=DIM, font=font(24))
        for _ in range(FPS * 4):
            encoder.stdin.write(slide.tobytes())
            count += 1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode the game cameras")
    return {"host":report["machine"], "pair":"A", "chapters_s":chapters, "seconds":count/FPS,
            "first_picture_aligned":True, "size":list(SIZE)}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    info = render(args.originals, args.output)
    args.output.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
