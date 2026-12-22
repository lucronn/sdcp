"""Play the original paired camera feeds at game speed and mark acknowledged clicks."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

from verify import PADS, read

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[1] / "site/fonts"
CROP = (128, 131, 592, 595)
SIDE = 396


def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


@lru_cache(maxsize=128)
def board(path):
    with Image.open(path) as jpg:
        return jpg.convert("RGB").crop(CROP).resize((SIDE, SIDE), Image.Resampling.LANCZOS)


def click_marks(score):
    for action, frame in zip(score["clicks"], score["applied_click_frames"], strict=True):
        x, y = action["x"], action["y"]
        pad = min(PADS, key=lambda name: (PADS[name][0]-x)**2 + (PADS[name][1]-y)**2)
        yield frame / 20, x, y, pad


def film(records, target):
    results = read(HERE / "results.json")["games"]
    title, label, body = font(36, True), font(22, True), font(19)
    paper, ink, muted = "#f6f4ed", "#1a2632", "#42505c"
    cmd = ["ffmpeg", "-loglevel", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "960x586", "-r", "20", "-i", "-", "-an", "-c:v", "libx264", "-crf", "19",
           "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(target)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for seed in ("a", "b"):
            cases = ("yellow-" + seed, "first-" + seed)
            feeds = [[frame for p in read(records / case / "pictures.json") for frame in p["recent"]]
                     for case in cases]
            marks = [list(click_marks(results[case])) for case in cases]
            for i, (seconds, _) in enumerate(feeds[1]):
                if seconds > 6:
                    break
                image = Image.new("RGB", (960, 586), paper)
                draw = ImageDraw.Draw(image)
                draw.text((36, 16), "Can it repeat the first flash?", font=title, fill=ink)
                draw.text((924, 31), f"{seconds:.2f} s", anchor="rt", font=label, fill=ink)
                draw.text((38, 72), f"Game {seed.upper()}   ·   Same seed and instructions. Both cameras at game speed.",
                          font=body, fill=muted)
                for col, (case, heading) in enumerate(zip(cases, ("Released contest player", "First-answer prototype"), strict=True)):
                    t, key = feeds[col][i]
                    assert t == seconds
                    x = 36 + col * 454
                    draw.text((x, 112), heading, font=label, fill=ink)
                    image.paste(board(records / case / "pictures" / (key + ".jpg")), (x+18,146))
                    applied = [point for point in marks[col] if point[0] <= seconds]
                    caption = "0 clicks"
                    if applied:
                        moment, px, py, pad = applied[-1]
                        caption = f"Click {len(applied)}   ·   {pad} at {moment:.2f} s"
                        if seconds - moment < .5:
                            cx = x + 18 + (px-CROP[0])*SIDE/(CROP[2]-CROP[0])
                            cy = 146 + (py-CROP[1])*SIDE/(CROP[3]-CROP[1])
                            draw.ellipse((cx-13,cy-13,cx+13,cy+13), outline="#111111",width=6)
                            draw.ellipse((cx-13,cy-13,cx+13,cy+13), outline="#ffffff",width=3)
                    draw.text((x, 550), caption, font=label, fill=ink)
                encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("records", type=Path)
    p.add_argument("output", type=Path)
    args = p.parse_args()
    film(args.records, args.output)
