"""Render the original decision pictures and measured evdev positions."""
import argparse
from bisect import bisect_right
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[3]
ASSETS = ROOT / "site/appearance-choice"
FONT = ROOT / "site/fonts"
PAPER, TEXT, MUTED, GREEN, LINE = "#f6f5ef", "#162d23", "#526459", "#146549", "#beccc2"
APP = {"mousepad": "Mousepad", "gnome-text-editor": "GNOME Text Editor"}


@lru_cache
def font(size, bold):
    return ImageFont.truetype(str(FONT / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


@lru_cache
def picture(name):
    return Image.open(ASSETS / "frames" / name).convert("RGB")


def label(draw, x, y, value, size, bold=False, color=TEXT):
    draw.text((x, y), value, font=font(size, bold), fill=color, anchor="lt")


def card(pair, seconds):
    frame = Image.new("RGB", (1280, 720), PAPER)
    draw = ImageDraw.Draw(frame)
    base, local = pair
    label(draw, 48, 36, "Which word still looks the same?", 52, True)
    label(draw, 50, 107, APP[base["app"]] + "  /  Two words were learned before the selection changed.", 25)
    elapsed_ms = max(0, (seconds-.4)*100)  # ten times slower than the measured movement
    for col, record in enumerate((base, local)):
        x, y = 48 + 603*col, 165
        draw.rounded_rectangle((x,y,x+580,590), 12, fill="#fffefa", outline=LINE,width=2)
        label(draw,x+22,y+20, ("Image to the controller","SDCP inside the VM")[col], 33, True)
        strip = record["camera"]
        index = max(0, bisect_right([s["ms"] for s in strip],elapsed_ms)-1)
        captured = picture(strip[index]["image"])
        factor = min(3.3, 524/captured.width, 213/captured.height)
        image = captured.resize((round(captured.width*factor),round(captured.height*factor)),Image.Resampling.NEAREST)
        overlay = ImageDraw.Draw(image)
        bx, by, _, _ = record["camera_bounds"]
        trajectory = [(round((px-bx)*factor),round((py-by)*factor)) for stamp,px,py in record["kernel_pointer"] if stamp<=elapsed_ms]
        if len(trajectory)>1:
            overlay.line(trajectory,fill="#af3916",width=3)
        if trajectory:
            px,py = trajectory[-1]
            overlay.ellipse((px-7,py-7,px+7,py+7),outline="#af3916",width=3)
        frame.paste(image,(x+(580-image.width)//2, y+88+(213-image.height)//2))
        size = record["native_png_bytes_to_controller"]
        label(draw,x+22,y+308,f"{size:,} image bytes",31,True,GREEN if not size else TEXT)
        trips = record["exchanges"]
        label(draw,x+22,y+360,f'{trips} round trip{"s" if trips!=1 else ""}   ·   {record["endpoint_ms"]:.0f} ms to return', 25)
    if base["endpoint_ms"] < local["endpoint_ms"]:
        outcome = f'Both landed on “{local["word"]}”. SDCP took {local["endpoint_ms"]-base["endpoint_ms"]:.0f} ms longer.'
    else:
        outcome = f'Both landed on “{local["word"]}” at pixel ({local["point"][0]}, {local["point"][1]}).'
    label(draw,50,615,outcome,31,True)
    label(draw,50,671,"Independent camera frames and kernel pointer positions. Movement shown at one-tenth speed.",21,False,MUTED)
    return frame


def render(movie, still):
    data = json.loads((ASSETS/"decisions.json").read_bytes())
    fps = 25
    with subprocess.Popen(["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
                           "-r",str(fps),"-i","-","-an","-c:v","libx264","-preset","fast","-crf","20",
                           "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)],stdin=subprocess.PIPE) as encoder:
        for word in ("spruce","hazel","larch","amber"):
            pair = [next(c for c in data["cases"] if c["word"]==word and c["route"]==route)
                    for route in ("native","local")]
            if word == "larch":
                card(pair,4).save(still)
            for tick in range(4*fps):
                encoder.stdin.write(card(pair,tick/fps).tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("movie", type=Path)
    parser.add_argument("still", type=Path)
    args = parser.parse_args()
    render(args.movie,args.still)
