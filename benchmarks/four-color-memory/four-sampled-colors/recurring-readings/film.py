"""Show actual reads and reused color samples on the last completed round of the Hard camera."""
from argparse import ArgumentParser
from bisect import bisect_right
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from unittest.mock import patch

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parents[1] / "visible-click-response/contest-selection/first-fade"
style = run_path(str(REFERENCE.parent / "film.py"))
font, picture = style["font"], style["picture"]
PAPER, INK, GREEN = style["PAPER"], style["INK"], style["GREEN"]


def read(path):
    return json.loads(path.read_bytes())


def capture(source, kit, camera, role):
    sys.path[:0] = [str(source), str(kit)]
    import flash_sequence as flash
    import jpeg_rows
    one = run_path(str(HERE.parent / "replay.py"))["one"]
    original_sample = flash.AddedLightSequence.sample
    original_bands = jpeg_rows.read_bands
    original_full = flash.thumbnail
    counts = Counter()
    ticks = []
    def sample(reader, jpeg):
        before = counts.copy()
        values = original_sample(reader, jpeg)
        ticks.append([reader.last_frame, counts["rows"]-before["rows"], counts["full"]-before["full"], values])
        return values
    def bands(*args):
        result = original_bands(*args)
        counts["rows"] += result is not None
        return result
    def full(*args):
        counts["full"] += 1
        return original_full(*args)
    with patch.object(flash.AddedLightSequence, "sample", sample), patch.object(jpeg_rows, "read_bands", bands), patch.object(flash, "thumbnail", full):
        one(source, kit, camera, role, False, HERE/"builds.json")
    return ticks


def make(camera, previous, trial, kit, output):
    def trace(source, role):
        return json.loads(subprocess.check_output([sys.executable,__file__,"--trace",source,kit,camera,"--role",role]))
    old, new = trace(previous,"previous"), trace(trial,"trial")
    assert [(t,v) for t,_,_,v in old] == [(t,v) for t,_,_,v in new]
    colors = {}
    total_before = total_after = 0
    reuse = []
    stats = {}
    for (t, rows, full, values), (_, revised, recheck, _) in zip(old,new,strict=True):
        total_before += rows
        total_after += revised
        stats[t] = (total_before, total_after)
        if rows and not revised and not full and not recheck:
            reuse.append(t)
        colors[t] = values
    measured = read(HERE/"mac-hard.json")["trace"]
    assert (total_before,total_after) == (measured["previous"]["band_reads"],measured["trial"]["band_reads"])
    frames = {round(t*20): key for row in read(camera/"pictures.json") for t,key in row["recent"]}
    rounds = read(REFERENCE/"full-after-rounds.json")["rounds"]
    last = max(r["last"] for r in rounds if r["completed"])
    first = last - 159
    assert any(first <= t <= last for t in reuse)
    size = (1120, 632)
    output.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1120x632","-r","20","-i","-",
               "-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for tick in range(first,last+1):
            canvas = Image.new("RGB",size,PAPER)
            d = ImageDraw.Draw(canvas)
            d.text((28,18),"Does this flash need another decode?",font=font(38,True),fill=INK)
            d.text((30,77),f"Level 49   ·   {tick/20:.2f} game seconds   ·   original speed",font=font(21),fill=INK)
            canvas.paste(picture(camera/"pictures"/(frames[tick]+".jpg")),(26,144))
            d.text((592,146),"Four-color readings since the start",font=font(25,True),fill=INK)
            for i, (title, value) in enumerate(zip(("Previous reader","Revised reader"),stats[tick],strict=True)):
                y = 204+i*90
                d.text((592,y),title,font=font(22),fill=INK)
                d.text((592,y+30),f"{value:,} decodes",font=font(31,True),fill=GREEN if i else INK)
            d.text((592,402),"Both readers saw these colors",font=font(19),fill=INK)
            for i,color in enumerate(colors[tick]):
                x = 594+i*56
                d.rounded_rectangle((x,444,x+42,486),8,fill=tuple(color),outline=INK,width=2)
            idx = bisect_right(reuse,tick)
            if idx and tick-reuse[idx-1] < 14:
                d.text((28,543),f"At {reuse[idx-1]/20:.2f}s the same picture returned. The revised reader reused its four colors.",
                       font=font(21),fill=GREEN)
            encoder.stdin.write(canvas.tobytes())
        end = Image.new("RGB",size,PAPER)
        d = ImageDraw.Draw(end)
        d.text((48,79),"The whole ten-minute recording",font=font(43,True),fill=INK)
        d.text((50,187),f"Previous reader     {total_before:,} decodes",font=font(33),fill=INK)
        d.text((50,255),f"Revised reader          {total_after:,} decodes",font=font(33,True),fill=GREEN)
        d.text((50,384),"Both answered all 2,999 turns with the same moves.",font=font(30),fill=INK)
        for _ in range(66):
            encoder.stdin.write(end.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Replay encoding failed")
    print({"first":first,"last":last,"reused_in_clip":sum(first<=t<=last for t in reuse),"rows":[total_before,total_after]})


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("--trace",nargs=3,type=Path)
    p.add_argument("--role",choices=["previous","trial"])
    p.add_argument("--make",nargs=5,type=Path)
    args=p.parse_args()
    if args.trace:
        print(json.dumps(capture(*args.trace,args.role)))
    else:
        make(*args.make)
