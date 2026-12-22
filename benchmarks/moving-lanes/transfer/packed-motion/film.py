"""Show the original May game and the two photographed strips used to measure river motion."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent


def render(source, game, output):
    sys.path.insert(0, str(source.resolve()))
    from moving_lanes import PaintedCourt, half_image, painted_shift
    packets = json.loads((game / "pictures.json").read_bytes())
    frames = {round(t*20): key for p in packets for t, key in p["recent"]}
    def jpeg(key):
        raw = (game / "pictures" / (key+".jpg")).read_bytes()
        assert sha256(raw).hexdigest() == key
        return raw
    first = packets[0]
    court = PaintedCourt.calibrate(half_image(jpeg(first["recent"][0][1])), half_image(jpeg(first["image"])))
    row = court.divider-2
    cards = json.loads((HERE.parent / "open-bays/combined/first-live-may.json").read_bytes())
    win = cards["final_landing"]["occupied_frame"]
    assert cards["route"]["notebook"] == json.loads((game/"practice.json").read_bytes())["notebook_sha256"]
    total = json.loads((HERE/"timing.json").read_bytes())["games"]["combined-live-may"]["median_cpu_ms"]
    fonts = HERE.parents[3] / "site/fonts"
    title = ImageFont.truetype(str(fonts/"dm-sans-bold.ttf"), 31)
    bold = ImageFont.truetype(str(fonts/"dm-sans-bold.ttf"), 24)
    small = ImageFont.truetype(str(fonts/"dm-sans.ttf"), 22)
    pen_color, soft, accent = "#f4f7f6", "#c3d0cc", "#a2edbd"
    cmd = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1200x554",
           "-r","20","-i","-","-an","-c:v","libx264","-threads","2","-crf","18",
           "-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    decisions = {p["frame"]:p for p in packets}
    chart = None
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as writer:
        for tick in range(win-140, win+31):
            if tick in decisions:
                packet = decisions[tick]
                t, old_key = packet["recent"][0]
                boards = [court.read(half_image(jpeg(key))) for key in (old_key, packet["image"])]
                shift = painted_shift(*boards, row) if all(b is not None for b in boards) else None
                chart = (boards, shift, round((packet["seconds"]-t)*1000)) if shift is not None else None
            page = Image.new("RGB",(1200,554),"#131c22")
            draw = ImageDraw.Draw(page)
            draw.text((26,14),"How the player measures a moving river lane",font=title,fill=pen_color)
            with Image.open(BytesIO(jpeg(frames[tick]))) as original:
                play = original.convert("RGB").crop((8,8,860,610)).resize((640,452), Image.Resampling.LANCZOS)
            if tick < win:
                # This recording uses two full-resolution camera pixels per reader pixel.
                y = round(2*court.ys[row]*640/852)
                radius = round(court.pitch*.39*2*640/852)
                ImageDraw.Draw(play).rectangle((0,y-radius,639,y+radius),outline=accent,width=2)
            page.paste(play,(26,64))
            draw.text((699,75),"Highlighted river lane",font=bold,fill=pen_color)
            if tick >= win:
                draw.text((699,144),"All five frogs are home.",font=bold,fill=accent)
            elif chart is None:
                draw.text((699,144),"Waiting for a readable position.",font=small,fill=soft)
            else:
                boards, shift, age = chart
                for board, top, label in zip(boards,(134,210),(f"{age} ms earlier","Current picture")):
                    draw.text((699,top-18),label,font=small,fill=soft)
                    strip = np.full((1,board.width,3), (45,57,73),dtype=np.uint8)
                    strip[0,board.strips[row]] = (162,237,189)
                    strip[0,~board.visible[row]] = (155,153,135)
                    page.paste(Image.fromarray(strip).resize((468,20),Image.Resampling.NEAREST),(699,top+17))
                direction = "right" if shift > 0 else "left" if shift < 0 else ""
                draw.text((699,268),f"Measured shift   {abs(shift):g} reader pixels {direction}".strip(),
                          font=small,fill=accent)
            draw.line((699,333,1167,333),fill="#526168",width=1)
            draw.text((699,355),"CPU across 449 decisions",font=bold,fill=pen_color)
            draw.text((699,400),f"Earlier reader      {total['earlier']/1000:.2f} s",font=small,fill=soft)
            draw.text((699,438),f"Packed reader     {total['revised']/1000:.2f} s",font=small,fill=accent)
            draw.text((26,520),f"Original May game   {tick/20:.2f} s",font=small,fill=soft)
            draw.text((1167,520),"449 matching controls",anchor="ra",font=small,fill=soft)
            writer.stdin.write(page.tobytes())
        writer.stdin.close()
        if writer.wait():
            raise RuntimeError("The motion replay could not be encoded")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("source","game","output"):
        cli.add_argument(name,type=Path)
    render(**vars(cli.parse_args()))
