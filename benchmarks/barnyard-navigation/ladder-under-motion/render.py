"""Render the recorded game and a magnified ladder at the original viewer speed."""
from bisect import bisect_right
from io import BytesIO
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

from verify import HERE, center, read


def render(destination):
    frames, pictures = read(HERE / "spectator.tar.xz")
    times = [(r["ns"]-frames[0]["ns"])/1e9 for r in frames]
    opening = Image.open(BytesIO(pictures[frames[0]["picture"]]))
    target = center(opening.crop((80, 200, 330, 360)))
    if target is None:
        raise ValueError("The opening picture has no unique ladder")
    font = ImageFont.load_default(size=17)
    cmd = ["ffmpeg", "-nostdin", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "960x540", "-r", "25", "-i", "pipe:0", "-an", "-c:v", "libx264",
           "-pix_fmt", "yuv420p", "-crf", "18", "-preset", "fast", "-movflags", "+faststart", str(destination)]
    encoder = subprocess.Popen(cmd, stdin=subprocess.PIPE)
    previous = None
    try:
        for i in range(round(times[-1]*25)+1):
            index = max(0, bisect_right(times, i/25)-1)
            digest = frames[index]["picture"]
            if digest != previous:
                game = Image.open(BytesIO(pictures[digest])).convert("RGB")
                crop = game.crop((80, 200, 330, 360))
                position = center(crop)
                scene = game.resize((960, 540), Image.Resampling.LANCZOS)
                draw = ImageDraw.Draw(scene)
                draw.rectangle((59,149,248,271), outline="#6ff2cf", width=2)
                draw.rectangle((562,49,946,334), fill="#132320", outline="#6ff2cf", width=2)
                draw.text((574,54), "Ladder close-up", fill="white", font=font)
                x0, y0 = 567, 80
                scene.paste(crop.resize((375,240), Image.Resampling.NEAREST), (x0,y0))
                reference = x0 + round(target*1.5)
                for y in range(y0, y0+240, 9):
                    draw.line((reference,y,reference,y+4), fill="#6ff2cf", width=2)
                label = "Reading unavailable" if position is None else f"{position-target:+g} px"
                draw.rectangle((564,319,944,352), fill="#132320")
                draw.text((575,324), "Dotted line is the start", fill="#6ff2cf", font=font)
                draw.text((935,324), label, fill="white", font=font, anchor="ra")
                current = scene.tobytes()
                previous = digest
            encoder.stdin.write(current)
    finally:
        encoder.stdin.close()
    if encoder.wait() != 0:
        raise RuntimeError("FFmpeg failed to render the spectator frames")


if __name__ == "__main__":
    render(Path(sys.argv[1]))
