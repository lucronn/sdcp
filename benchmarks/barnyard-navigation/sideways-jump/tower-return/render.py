"""Render the two timestamped spectator excerpts at their recorded speed."""
from bisect import bisect_right
from io import BytesIO
from math import ceil
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from check import HERE, check, ledge, read


def font(size):
    for path in ("/System/Library/Fonts/Supplemental/Verdana.ttf",
                 "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"):
        if Path(path).is_file():
            return ImageFont.truetype(path, size)
    return ImageFont.load_default(size=size)


def render():
    verified = check()
    target, level = verified["target"]
    title_font, label_font, body_font = (font(s) for s in (35, 19, 24))
    fps = 15
    output = HERE / "replay.mp4"
    cmd = ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24",
           "-s", "1280x720", "-r", str(fps), "-i", "-", "-an", "-c:v", "libx264",
           "-crf", "18", "-pix_fmt", "yuv420p", "-movflags", "+faststart", str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as proc:
        try:
            for stage, headline, detail in (
                ("sideways", "Jump right", "SDCP holds D and taps Space. Watch the white ledge move and settle."),
                ("return", "Find the same spot again", "SDCP reads the ledge after each left step. Its target is within 2 pixels."),
            ):
                rows, pictures = read(HERE / (stage + "-viewer.tar.xz"))
                times = [r["ns"] for r in rows]
                canvases = {}
                for key, data in pictures.items():
                    arena = Image.open(BytesIO(data)).convert("RGB")
                    frame = Image.new("RGB", (1280, 720), "#162027")
                    draw = ImageDraw.Draw(frame)
                    draw.text((24, 12), "MAGADEATH  /  SDCP ON THE LIVE VPS", font=label_font, fill="#a8c6c8")
                    draw.text((23, 41), headline, font=title_font, fill="#ffffff")
                    draw.text((24, 103), "Spectator view", font=label_font, fill="white")
                    draw.text((864, 103), "The landmark SDCP reads", font=label_font, fill="white")
                    frame.paste(arena.resize((816,459),Image.Resampling.LANCZOS),(24,140))
                    crop = arena.crop((390,188,638,428))
                    draw.rectangle((24+round(390*816/1280),140+round(188*459/720),
                                    24+round(638*816/1280),140+round(428*459/720)),outline="#91f0e1",width=2)
                    scale = 1.60
                    frame.paste(crop.resize((397,384), Image.Resampling.NEAREST), (864,140))
                    xy = ledge(crop)
                    if xy is not None:
                        x,y = 864+round(xy[0]*scale),140+round(xy[1]*scale)
                        draw.ellipse((x-8,y-8,x+8,y+8),outline="#55ffee",width=2)
                        first = 864 + round(target*scale)
                        draw.line((first,140,first,155),fill="#ffdf83",width=3)
                        draw.text((864,545), f"{abs(target-xy[0])} px from starting column",font=body_font,fill="#91f0e1")
                        draw.text((864,582), f"Vertical offset  {xy[1]-level:+d} px",font=label_font,fill="white")
                    draw.text((24,642),detail,font=body_font,fill="white")
                    canvases[key] = frame.tobytes()
                for i in range(ceil((times[-1]-times[0])*fps/1e9)+1):
                    index = bisect_right(times,times[0]+round(i*1e9/fps))-1
                    proc.stdin.write(canvases[rows[index]["picture"]])
        finally:
            proc.stdin.close()
        if proc.wait():
            raise RuntimeError("FFmpeg could not write the replay")


if __name__ == "__main__":
    render()
