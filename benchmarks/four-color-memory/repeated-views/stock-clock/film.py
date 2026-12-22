"""Show actual decision pictures against the two measured request clocks."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from math import ceil
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from capture_flight import HERE, read

SIZE = 1280, 652
FPS, SPEED = 20, 4
INK, MUTED, GREEN = "#edf3f6", "#bac9d0", "#a4e0c8"
BACKGROUND = "#101d28"


@lru_cache
def font(size, bold=False):
    filename = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(HERE.parents[3] / "site/fonts" / filename), size)


class Track:
    def __init__(self, root, name):
        self.images = root / "pictures"
        self.rows = read(root / name / "turns.json")
        origin = self.rows[0]["request_ns"]
        self.requests = [(row["request_ns"] - origin) / 1e9 for row in self.rows]
        self.replies = [(row["reply_ns"] - origin) / 1e9 for row in self.rows]
        calls = [json.loads(line) for line in (root/name/"callback.jsonl").read_bytes().splitlines()]
        assert [c["frame"] for c in calls] == [row["frame"] for row in self.rows]
        self.cpu_ms = [0.0]
        for call in calls:
            self.cpu_ms.append(self.cpu_ms[-1] + call["agent_thread_cpu_ns"] / 1e6)

    @lru_cache(maxsize=4)
    def image(self, index):
        with Image.open(self.images/(self.rows[index]["image"]+".jpg")) as pic:
            copy = pic.convert("RGB")
            copy.thumbnail((600,338), Image.Resampling.LANCZOS)
            return copy

    def paint(self, canvas, x, elapsed, label):
        index = max(0, bisect_right(self.requests, elapsed) - 1)
        count = bisect_right(self.replies, elapsed)
        row = self.rows[index]
        pic = self.image(index)
        d = ImageDraw.Draw(canvas)
        d.text((x,102), label, font=font(33,True), fill=INK)
        canvas.paste(pic,(x+(600-pic.width)//2,158+(338-pic.height)//2))
        d.text((x,510), f"Game clock  {row['seconds']:.1f} s", font=font(32,True), fill=INK)
        d.text((x,558), f"Decision CPU  {self.cpu_ms[count]:,.0f} ms", font=font(28), fill=GREEN)


def end_card(result):
    canvas = Image.new("RGB",SIZE,BACKGROUND)
    draw = ImageDraw.Draw(canvas)
    draw.text((38,36),"Real time to play 30 game seconds",font=font(51,True),fill=INK)
    draw.text((38,146),"Order",font=font(29),fill=MUTED)
    draw.text((600,146),"Live",font=font(29),fill=MUTED)
    draw.text((878,146),"Playback",font=font(29),fill=MUTED)
    for y, key, order in ((218,"A","Live first"),(329,"B","Playback first")):
        draw.text((38,y),order,font=font(38,True),fill=INK)
        if not result["pairs"][key]["valid"]:
            draw.text((600,y),"Comparison withheld",font=font(34,True),fill=MUTED)
            continue
        for x, mode in ((600,"live"),(878,"playback")):
            seconds = result["runs"][key+"-"+mode]["episode_wall_s"]
            draw.text((x,y),f"{seconds:.1f} s",font=font(43,True),fill=INK)
    if result["both_pairs_matched"]:
        footer = "All 149 replies and 596 delivered pictures matched in each pair."
    else:
        matched = sum(pair["valid"] for pair in result["pairs"].values())
        footer = f"{matched} of 2 pairs matched all pictures, controls and outcomes."
    draw.text((38,501),footer,font=font(33,True),fill=GREEN)
    cash = result["runs"]["A-live"]["pictured_peak"]
    if result["pairs"]["A"]["valid"] and cash:
        detail = f"First pair at {cash['seconds']:.1f} game seconds  ·  ${cash['cash']:,} and {cash['ships']} ships"
    else:
        detail = "Six-core Debian guest  ·  Organizer’s public flight"
    draw.text((38,572),detail,font=font(28),fill=MUTED)
    return canvas


def render(raw, result, output):
    chosen = "B" if result["pairs"]["B"]["valid"] and not result["pairs"]["A"]["valid"] else "A"
    tracks = [Track(raw, chosen+"-"+role) for role in ("live","playback")]
    length = max(t.replies[-1] for t in tracks)
    frames = ceil(length*FPS/SPEED) + 1
    base = Image.new("RGB", SIZE, BACKGROUND)
    draw = ImageDraw.Draw(base)
    draw.text((32,20),"Two ways to fly Asteroid Capitalist",font=font(48,True),fill=INK)
    command = ["ffmpeg","-nostdin","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24",
               "-s","1280x652","-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-threads","1",
               "-preset","veryfast","-crf","21","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as ff:
        for index in range(frames):
            elapsed = min(length, index*SPEED/FPS)
            canvas = base.copy()
            tracks[0].paint(canvas,32,elapsed,"Player chooses each move")
            tracks[1].paint(canvas,648,elapsed,"Replay checks each picture")
            d = ImageDraw.Draw(canvas)
            d.text((33,610),f"{elapsed:.1f} real seconds since first request   ·   4× playback",
                   font=font(24),fill=MUTED)
            ff.stdin.write(canvas.tobytes())
        tail = end_card(result).tobytes()
        for _ in range(4*FPS):
            ff.stdin.write(tail)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("ffmpeg did not finish encoding the flight comparison")
    return {"pair":chosen, "fps":FPS, "speed":SPEED, "summary_s":frames/FPS, "duration_s":frames/FPS+4}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("originals","results","output","chapters"):
        cli.add_argument(name,type=Path)
    args = cli.parse_args()
    chapters = render(args.originals,read(args.results),args.output)
    args.chapters.write_text(json.dumps(chapters,indent=2)+"\n")
