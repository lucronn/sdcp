"""Put the original parent and trial recordings side by side at the first changed reply."""
from functools import lru_cache
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


@lru_cache
def typeface(fonts, size, bold):
    return ImageFont.truetype(str(fonts / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def text(draw, fonts, x, y, value, size, color="#f4f0e6", bold=False):
    draw.text((x, y), value, font=typeface(fonts, size, bold), anchor="lt", fill=color)


def frames(path, first, count, size):
    raw = subprocess.check_output(["ffmpeg", "-v", "error", "-threads", "1", "-ss",
                                   str((first // 4 - 1) / 5), "-i", str(path), "-filter_threads", "1",
                                   "-vf", f"scale={size[0]}:{size[1]}:flags=lanczos",
                                   "-frames:v", str(count), "-threads", "1", "-f", "rawvideo",
                                   "-pix_fmt", "rgb24", "-"])
    stride = size[0] * size[1] * 3
    assert len(raw) == count * stride
    return [Image.frombytes("RGB", size, raw[i:i + stride]) for i in range(0, len(raw), stride)]


def render(study, output):
    report = json.loads((output / "fresh-december.json").read_bytes())
    fork = report["fork"]
    if not fork or not report["conditions"]["same_prefix"]:
        raise ValueError("A side-by-side at the decision needs matching game clocks and the original fork")
    first = fork["frame"]
    size, count = (576, 360), 17
    before = study.parent / "practice-score-references/flower-retries/exit-charge/second-arrow/spare-charge/supply-shortage/full-december-supply-rule.mp4"
    clips = [frames(f, first, count, size) for f in (before, output / "full-december.mp4")]
    fonts = study.parents[1] / "site/fonts"
    panel_x = (42, 662)
    arrival = report["arrival"]

    def picture(i, ending=False):
        image = Image.new("RGB", (1280, 720), "#11262b")
        draw = ImageDraw.Draw(image)
        text(draw, fonts, 42, 29, "Two charge. The stairs are one move left.", 46, bold=True)
        when = (first + 4*i) / 20
        text(draw, fonts, 44, 102, f"December 11 practice game   ·   {int(when)//60}:{when%60:04.1f}", 25, "#bcd1ce")
        for x, name, key, clip in zip(panel_x, ("Previous player", "Revised player"),
                                      (report["parent_key"], fork["key"]), clips):
            text(draw, fonts, x, 160, name, 32, bold=True)
            text(draw, fonts, x, 207, "Chose " + key.removeprefix("Arrow"), 24, "#93edc8")
            image.paste(clip[i], (x, 266))
        if ending:
            line = (f"Ten-minute bests were {report['parent']['best_score']:,} points before, "
                    f"{report['candidate']['best_score']:,} with the revised player.")
        elif arrival and first + 4*i >= arrival["frame"]:
            line = f"The revised player reached floor {arrival['floor']} with {arrival['score']:,} points."
        elif i:
            line = "Watch the floor and charge counters after the move."
        else:
            line = f"Same picture. Floor {fork['floor']}, {fork['nutrients']} food and {fork['battery']} charge."
        text(draw, fonts, 42, 657, line, 28)
        return image.tobytes()

    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "1280x720",
           "-r", "10", "-i", "-", "-an", "-c:v", "libx264", "-crf", "17", "-preset", "veryfast",
           "-threads", "1", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output / "one-move-to-the-stairs.mp4")]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        def send(image, n):
            for _ in range(n):
                encoder.stdin.write(image)
        send(picture(0), 26)
        for i in range(count):
            send(picture(i), 2)
        send(picture(count-1, ending=True), 60)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Failed to encode the twelve-second comparison")


if __name__ == "__main__":
    root = Path(__file__).resolve().parent
    render(Path(sys.argv[1]).resolve() if len(sys.argv)>1 else root,
           Path(sys.argv[2]).resolve() if len(sys.argv)>2 else root)
