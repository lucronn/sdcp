"""Show native Ubuntu camera crops before and during each disputed forward walk."""

from argparse import ArgumentParser
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from distant_step import journal
from survey_review import photo


def render(cameras, report, output):
    font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
    title, label, score, small = [ImageFont.truetype(str(font), size) for size in (38, 25, 34, 20)]
    fps = 20
    color = {"text": "#f3f3ed", "distant": "#9be6ff", "near": "#fbc071"}
    encoder = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
               "-s", "1136x708", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
               "-threads", "2", "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", output]
    with subprocess.Popen(encoder, stdin=subprocess.PIPE) as process:
        for name, case in [("April", "c"), ("October", "h")]:
            root = cameras / case
            ticks = journal(root)[3]
            walk = report[name]["disputed_walk"]
            start, end = (round(walk[k]*20) for k in ("from_seconds", "to_seconds"))
            assert [ticks[t] for t in (start, end)] == walk["pictures"]
            crop_x, crop_y = 361 if case == "c" else 397, 293
            panels = (24, 578)
            width, height = 264, 214
            available = sorted(ticks)
            # Hold the opening and result. The middle section plays every supplied
            # picture in order at a quarter of the original organizer clock.
            for tick in [start]*8 + [t for t in range(start, end+1) for _ in range(4)] + [end]*40:
                canvas = Image.new("RGB", (1136, 708), "#142329")
                draw = ImageDraw.Draw(canvas)
                draw.text((24, 18), "Did the player move forward?", font=title, fill=color["text"])
                draw.text((1106, 30), f"{name} maze  ·  Ubuntu", font=small, fill=color["text"], anchor="rt")
                for side, shown in enumerate((start, tick)):
                    x = panels[side]
                    key = ticks[available[bisect_right(available, shown)-1]]
                    with photo(root, key) as original:
                        region = original.crop((crop_x, crop_y, crop_x+width, crop_y+height))
                        canvas.paste(region.resize((width*2, height*2), Image.Resampling.NEAREST), (x, 121))
                    caption = "Before" if side == 0 else ("After" if shown == end else "Recorded walk")
                    draw.text((x, 77), caption, font=label, fill=color["text"])
                    draw.text((x+width*2, 83), f"{shown/20:.2f} s", font=small, fill=color["text"], anchor="rt")
                    if side == 0 or shown == end:
                        for ray, wall_height, tint in [
                            (500, walk["center_height_pixels"][side], color["distant"]),
                            (walk["near_columns_x"][side], walk["near_height_pixels"][side], color["near"]),
                        ]:
                            mark = x+(ray-crop_x)*2
                            top = 121+(380-crop_y)*2
                            bottom = top+wall_height*2
                            for line in [(mark,top,mark,bottom), (mark-5,top,mark+5,top),
                                         (mark-5,bottom,mark+5,bottom)]:
                                draw.line(line, fill="#26353a", width=5)
                                draw.line(line, fill=tint, width=3)
                for field, x, text, tint in [
                    ("center_height_pixels", 24, "Distant wall", color["distant"]),
                    ("near_height_pixels", 578, "Nearer wall", color["near"]),
                ]:
                    before, after = walk[field]
                    value = f"{before} → {after} px" if tick == end else f"{before} px before the walk"
                    draw.text((x, 572), text, font=label, fill=tint)
                    draw.text((x, 611), value, font=score, fill=color["text"])
                draw.text((24, 672), "Brackets measure wall height in the original game picture.", font=small, fill=color["text"])
                process.stdin.write(canvas.tobytes())
        process.stdin.close()
        if process.wait():
            raise RuntimeError("FFmpeg could not encode the replay")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("cameras", "measurements", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    render(args.cameras, json.loads(args.measurements.read_bytes()), args.output)
