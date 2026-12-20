"""Render the public Linux recording and the actual board-filter calls at game speed."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FILTER = HERE.parents[2] / "maze-exact-reuse"
sys.path.insert(0, str(FILTER))
changed_spans = run_path(str(FILTER / "verify.py"))["changed_spans"]


def font(size, bold=False):
    for name in (("DejaVuSans-Bold.ttf", "Arial Bold.ttf") if bold else ("DejaVuSans.ttf", "Arial.ttf")):
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default(size=size)


def render(asset, output):
    manifest = json.loads((HERE.parent / "prefix-asset.json").read_bytes())
    assert sha256(asset.read_bytes()).hexdigest() == manifest["sha256"]
    trace = json.loads((HERE / "filter-calls.json").read_bytes())
    measured = json.loads((HERE / "measurements.json").read_bytes())
    assert trace["actions_sha256"] == measured["actions_sha256"]
    with tarfile.open(asset) as tape:
        turns = list(map(json.loads, tape.extractfile("turns.jsonl")))
        photos = {Path(m.name).stem:tape.extractfile(m).read() for m in tape if m.name.endswith(".jpg")}
    assert len(turns) == 128 and all(sha256(data).hexdigest()==key for key,data in photos.items())
    calls = {c["current"][0]:c for c in trace["calls"]}
    tile = 1000/22
    left, top = (1600-30*tile)/2, (1000-20*tile)/2
    box = left, top, left+30*tile, top+20*tile
    title, label, value, note = font(38,True), font(23,True), font(26), font(19)
    orange, ink, secondary = "#ffb14e", "#f3f5f6", "#b7c9cf"
    last_image = last_key = None
    reported = []
    command = ["ffmpeg","-v","error","-n","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
               "-framerate","5","-i","pipe:0","-an","-c:v","libx264","-threads","2",
               "-preset","veryfast","-crf","19","-r","25","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        for row in turns:
            frame, digest = row["frame"], row["image_sha256"]
            with Image.open(BytesIO(photos[digest])) as original:
                assert original.size == (1600,1000) and original.mode == "RGB"
                current = original.copy()
            board = current.resize((720,480), Image.Resampling.BILINEAR, box=box)
            mask = Image.new("L", board.size)
            count = 0
            if frame in calls:
                call = calls[frame]
                assert call["current"] == [frame, digest]
                if call["previous"] is None:
                    mask.paste(255, (0,0,720,480))
                    count = 14400
                else:
                    assert call["previous"] == last_key
                    painter = ImageDraw.Draw(mask)
                    for x,y in changed_spans(last_image,current,box):
                        painter.line((x,y,x+23,y), fill=255)
                        count += 1
                last_image, last_key = current, call["current"]
            ghost = Image.blend(Image.new("RGB",board.size,"#081416"),board,.39)
            highlighted = Image.composite(Image.new("RGB",board.size,orange),ghost,mask)
            canvas = Image.new("RGB",(1280,720),"#101b20")
            draw = ImageDraw.Draw(canvas)
            draw.text((34,25),"What the maze player resized",font=title,fill=ink)
            draw.text((1244,42),f"Linux practice replay   {row['seconds']:04.1f} s",font=note,fill=secondary,anchor="ra")
            draw.line((34,89,1246,89),fill="#34494f",width=1)
            draw.text((34,107),"Complete board reading",font=label,fill=ink)
            draw.text((658,107),"Resized this turn",font=label,fill=orange)
            for x,picture in ((34,board),(658,highlighted)):
                canvas.paste(picture.resize((588,392),Image.Resampling.LANCZOS),(x,150))
            action = (row["params"].get("key") or row["tool"]).removeprefix("Arrow")
            draw.text((34,569),f"Frame {frame}     Move  {action}",font=value,fill=ink)
            repaint = f"{count:,} of 14,400 board strips" if frame in calls else "No board resize requested"
            draw.text((658,569),repaint,font=value,fill=ink)
            draw.line((34,626,1246,626),fill="#34494f",width=1)
            reduction = measured["hosts"]["linux"]["cpu_ns"]["median_paired_reduction_percent"]
            draw.text((34,650),f"128 matching decisions    ·    {reduction:.0f}% less player CPU on Linux",font=label,fill=ink)
            encoder.stdin.write(canvas.tobytes())
            reported.append(dict(frame=frame, filter_called=frame in calls, refreshed=count))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return dict(frames=len(turns), resizes=len(calls), strips_per_board=14400, frames_shown=reported)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("asset", type=Path)
    parser.add_argument("output", type=Path)
    a = parser.parse_args()
    print(json.dumps(render(a.asset, a.output), indent=2))
