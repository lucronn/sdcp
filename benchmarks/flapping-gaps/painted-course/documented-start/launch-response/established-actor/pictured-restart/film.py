"""Compare the live June 18 cameras around the accepted second start."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

from PIL import Image, ImageDraw
from native import STUDY, load
sys.path.insert(0, str(STUDY))
from audit import frames

font = run_path(str(STUDY.parent / "court-and-opening/film.py"))["font"]


def render(root, measurement, dest):
    case = load(measurement)["june18"]
    left, right = case["parent"], case["revised"]
    split = case["first_different_action"]
    if (not split["earlier_cameras_match"] or split["decision"] != 528
            or left["first_life"] != right["first_life"] or len(right["lives"]) < 2):
        raise ValueError("The cameras do not establish this comparison")
    if not right["titles"][1]["accepted_starts"] or left["titles"][1]["end"] != 596:
        raise ValueError("The expected start and title hold were not observed")
    sets = [root / "june18-parent", root / "june18-revised"]
    timelines = [frames(d) for d in sets]
    @lru_cache(maxsize=16)
    def camera(side, frame):
        key = timelines[side][frame]
        raw = (sets[side] / "pictures" / (key + ".jpg")).read_bytes()
        if sha256(raw).hexdigest() != key:
            raise ValueError("Camera frame changed")
        with Image.open(BytesIO(raw)) as image:
            w, h = image.size
            court = image.crop((w//2-round(.335*h), 0, w//2+round(.335*h), h))
            court.thumbnail((390,430), Image.Resampling.LANCZOS)
            return court.convert("RGB")
    def status(record, frame):
        if any(t["start"] <= frame <= t["end"] for t in record["titles"]):
            return "Title screen"
        for i, life in enumerate(record["lives"], start=1):
            if life["start"] <= frame <= life["end"]:
                seen = [c["score"] for c in life["changes"] if c["frame"] <= frame]
                return f"Life {i}   ·   {seen[-1]} gates" if seen else f"Life {i}"
        return ""
    title, label, body, small = font(32,True), font(22,True), font(20), font(16)
    ticks = [t for t in list(range(1,10)) + list(range(461,597))
             for _ in range({4:26, 464:25, 520:20, 528:36, 596:34}.get(t,1))]
    dest.parent.mkdir(parents=True, exist_ok=True)
    encoder = subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-n",
        "-f","rawvideo","-pixel_format","rgb24","-video_size","1040x640","-framerate","20","-i","-",
        "-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",
        str(dest)], stdin=subprocess.PIPE)
    try:
        for t in ticks:
            out = Image.new("RGB",(1040,640),"#101b24")
            pen = ImageDraw.Draw(out)
            pen.text((30,18), "The game needed one more Space press", font=title, fill="white")
            pen.text((1010,29), f"{t/20:.2f} s", anchor="ra", font=body, fill="#c5d9e2")
            for i,(name,color,record) in enumerate((("Previous player","#f2bb97",left),("Recognizes the opening","#a7e4c5",right))):
                x = 30+i*502
                pen.line((x,70,x+474,70), fill=color, width=3)
                pen.text((x,82),name,font=label,fill=color)
                pen.text((x+474,85),status(record,t),anchor="ra",font=small,fill="white")
                im = camera(i,t)
                out.paste(im,(x+(474-im.width)//2,115))
            caption = ("Both players start from this screen." if t < 461 else
                       "Both players clear eight gates on the same flight." if t < 500 else
                       "After the loss, Space takes both players back to the opening." if t < 528 else
                       "At 26.40 s, the revised player recognizes the opening and presses Space." if t < 542 else
                       "The previous player stays on the title. The revised player is flying again.")
            pen.text((30,561),caption,font=body,fill="white")
            pen.text((30,608),"June 18 practice course   /   Original organizer cameras   /   Opening, then 23.05–29.80 s with holds",font=small,fill="#a6bac4")
            encoder.stdin.write(out.tobytes())
    finally:
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return dict(frames=len(ticks), fps=20, bytes=dest.stat().st_size, sha256=sha256(dest.read_bytes()).hexdigest())


if __name__ == "__main__":
    print(json.dumps(render(*map(Path, sys.argv[1:])),indent=2))
