"""Replay the timed spectator pictures with a magnified view of each landmark."""

from bisect import bisect_right
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "sideways-jump"))
from spectator import read


def render():
    results = json.loads((HERE / "results.json").read_text())
    frames, pictures = read(HERE / "spectator.tar.xz")
    jump = results["jump"]["spectator_frames"]
    steps = results["return"]["spectator_frames"]
    times = [f["ns"] for f in frames]
    start, end = times[jump[0]], min(times[-1], times[steps[-1]] + 1_300_000_000)
    font = ImageFont.load_default(size=23)
    small = ImageFont.load_default(size=17)
    opts = ["ffmpeg", "-nostdin", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
            "-s", "960x698", "-r", "20", "-i", "pipe:0", "-an", "-c:v", "libx264",
            "-threads", "2", "-crf", "19", "-preset", "fast", "-pix_fmt", "yuv420p",
            "-movflags", "+faststart", str(HERE / "replay.mp4")]
    with subprocess.Popen(opts, stdin=subprocess.PIPE) as recorder:
        for tick in range(start, end, 50_000_000):
            i = bisect_right(times, tick) - 1
            if i < steps[0]:
                base = jump[0]
                box = (505, 224, 595, 283)
                title = "Jumping right"
                caption = "Watch the corner of the tower."
                if i >= jump[1]:
                    caption = "The tower moved 17 pixels down during the jump."
                if i >= jump[2]:
                    caption = "On landing, the tower is level and 18 pixels left."
            else:
                base = steps[1]
                box = (496, 354, 595, 417)
                title = "Returning to the striped barrier"
                caption = "SDCP picks a stripe and steps right."
                if i >= steps[2]:
                    caption = "The stripe moved 18 pixels. SDCP pressed left."
                if i >= steps[3]:
                    caption = "Still 5 pixels away. One more left press."
                if i >= steps[4]:
                    caption = "The stripe settled 2 pixels from its start."
            with Image.open(BytesIO(pictures[frames[i]["picture"]])) as img:
                canvas = Image.new("RGB", (960, 698), "#141920")
                canvas.paste(img.resize((960, 540), Image.Resampling.LANCZOS))
                draw = ImageDraw.Draw(canvas)
                draw.rectangle(tuple(round(v * .75) for v in box), outline="#70f4bf", width=2)
                for frame_index, left, label in ((base, 610, "START"), (i, 786, "REPLAY FRAME")):
                    with Image.open(BytesIO(pictures[frames[frame_index]["picture"]])) as original:
                        crop = original.crop(box).resize((158, 100), Image.Resampling.NEAREST)
                        canvas.paste(crop, (left, 577))
                    draw.text((left, 550), label, font=small, fill="#aebfc9")
                draw.text((21, 568), title, font=font, fill="#ffffff")
                draw.text((21, 613), caption, font=small, fill="#d6e0e6")
                recorder.stdin.write(canvas.tobytes())
        recorder.stdin.close()
        if recorder.wait():
            raise RuntimeError("FFmpeg failed")


if __name__ == "__main__":
    render()
