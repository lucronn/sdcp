"""Play two Linux practice cameras alongside the measured browser and participant clocks."""
from argparse import ArgumentParser
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw

from measure import DRAW_STAGES, FLAG, HERE, read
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


def render(raw, output, events=None):
    report = read(raw / "results.json")
    host = {"x86_64": "x86-64", "aarch64": "ARM64"}[report["machine"]["architecture"]]
    labels = {FLAG: "Frame-rate limit switched off", DRAW_STAGES: "Finish all stages before drawing"}
    launches = [read(raw / f"{game}-trial-A" / "launch.json")["options"] for game, _ in GAMES]
    flag, = [flag for flag in labels if all(flag in args for args in launches)]
    for game, _ in GAMES:
        if flag in read(raw / f"{game}-stock-A" / "launch.json")["options"]:
            raise ValueError("Both cameras used the trial switch")
        if events:
            stock = report["games"][game]["A"]["arms"]["stock"]
            if any(stock[key] != value for key, value in events[game]["standard"].items()):
                raise ValueError("Event clocks refer to a different standard game")
    if flag == DRAW_STAGES:
        scale = max(report["games"][game]["A"]["arms"][role]["median_picture_wait_ms"]
                    for game, _ in GAMES for role in ("stock", "trial"))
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
                pen.text((34,80), f"First pair on {host} Ubuntu. Both cameras replay on the same wall clock.",
                         fill=DIM, font=font(22))
                for x, role, name, (rows,times) in zip((32,656),("stock","trial"),
                        ("Stock Chromium", labels[flag]),streams):
                    current = rows[max(0, bisect_right(times, wall)-1)]
                    image = photo(raw / "pictures" / (current["image"]+".jpg"))
                    pen.text((x,143), name, fill=WHITE if role == "stock" else TEAL, font=font(26,True))
                    slide.paste(image, (x + (592-image.width)//2, 188+(375-image.height)//2))
                    pen.text((x,574), f"Game clock   {current['seconds']:.1f} s", fill=WHITE, font=font(25,True))
                    total = pair["arms"][role]["episode_wall_s"]
                    duration_label = "Whole 30-second game" if flag == FLAG else "Time for 30 seconds of play"
                    pen.text((x,615), f"{duration_label}   {total:.1f} wall seconds", fill=DIM, font=font(21))
                pen.text((32,674), f"{wall:.1f} real seconds since each first decision picture.",
                         fill=TEAL,font=font(22))
                encoder.stdin.write(slide.tobytes())
                count += 1
        chapters["picture_wait"] = count / FPS
        slide = Image.new("RGB", SIZE, BG)
        pen = ImageDraw.Draw(slide)
        pen.text((40,46), "How long did pictures take?", fill=WHITE, font=font(48,True))
        subtitle = (f"30 game seconds on stock {host} Ubuntu. First run of each game." if flag == FLAG
                    else f"Median wait for one rendered picture on {host} Ubuntu. First pair of each game.")
        pen.text((42,121), subtitle,
                 fill=DIM, font=font(26))
        for i, (game, title) in enumerate(reversed(GAMES)):
            pair = report["games"][game]["A"]["arms"]
            stock = pair["stock"]
            wall = stock["episode_wall_s"]
            wait = stock["frame_timing"]["wait_for_picture_s"]
            y = 233 + 180*i
            pen.text((43,y), title, fill=WHITE, font=font(32,True))
            caption = f"{wait:.1f} of {wall:.1f} seconds waiting for pictures"
            if flag == DRAW_STAGES:
                standard, trial = (pair[r]["median_picture_wait_ms"] for r in ("stock", "trial"))
                caption = f"Stock  {standard:.1f} ms     Trial  {trial:.1f} ms"
            pen.text((1235,y), caption,
                     anchor="ra", fill=TEAL, font=font(30,True))
            if flag == FLAG:
                pen.rectangle((43,y+63,1235,y+94),fill="#354957")
                pen.rectangle((43,y+63,43+round(1192*wait/wall),y+94),fill=TEAL)
            else:
                pen.rectangle((43,y+58,43+round(1192*standard/scale),y+72),fill=WHITE)
                pen.rectangle((43,y+82,43+round(1192*trial/scale),y+96),fill=TEAL)
        clock_label = ("Measured from the end of each game update until Chromium supplied its picture." if flag == FLAG
                       else "Timed from the start of the organizer’s picture wait until it returned a fresh frame.")
        pen.text((43,626), clock_label,
                 fill=DIM, font=font(24))
        for _ in range(FPS * 4):
            encoder.stdin.write(slide.tobytes())
            count += 1
        if events:
            chapters["chrome_stamp"] = count / FPS
            slide = Image.new("RGB", SIZE, BG)
            pen = ImageDraw.Draw(slide)
            pen.text((40,46), "Where does one picture wait?", fill=WHITE, font=font(48,True))
            pen.text((42,121), f"Separate stock runs on {host} Ubuntu. Median time per frame.",
                     fill=DIM, font=font(26))
            pen.text((44,198), "Game update to Chromium’s picture stamp", fill=WHITE, font=font(24,True))
            pen.text((661,198), "Picture stamp to receipt in Python", fill=TEAL, font=font(24,True))
            for i, (game, title) in enumerate(reversed(GAMES)):
                sample = events[game]["clock"]
                before = sample["update_to_chrome_stamp"]["median_ms"]
                after = sample["chrome_stamp_to_python"]["median_ms"]
                y = 291 + i * 148
                pen.text((43,y), title, fill=WHITE, font=font(32,True))
                for x, value, color in ((44,before,WHITE), (661,after,TEAL)):
                    pen.text((x,y+52), f"{value:.1f} ms", fill=color, font=font(30,True))
            pen.text((43,630), "Chromium stamps the frame before it encodes the JPEG.",
                     fill=DIM, font=font(25))
            for _ in range(FPS * 5):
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
    cli.add_argument("--events", type=Path, help="Append the separate stock event clocks for this host")
    args = cli.parse_args()
    info = render(args.originals, args.output, read(args.events) if args.events else None)
    args.output.with_suffix(".json").write_text(json.dumps(info, indent=2) + "\n")
