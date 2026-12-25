"""Show the source and both verified native outlines from two original screen recordings."""
from ctypes import CDLL
from functools import lru_cache
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont, ImageOps
from compare import HERE, REPO, digest, measure

W, H = 1120, 600
PAPER, INK, SUB, GREEN = "#f8f7f1", "#202d2b", "#4b5955", "#006755"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(REPO / "site/fonts" / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


def originals(kit, source, old, new):
    sys.path[:0] = [str(source), str(kit)]
    from agent import game_thumbnail
    from change_scan import contrast_reader, ContrastOutline

    def readers():
        pair = []
        for path in (old, new):
            fn = CDLL(str(path)).sdcp_contrast_outline_v1
            fn.argtypes, fn.restype = contrast_reader().argtypes, contrast_reader().restype
            pair.append(ContrastOutline(fn))
        return pair

    def masks(pair, gray):
        both = [r.read(gray,35) for r in pair]
        assert both[0].tobytes() == both[1].tobytes() == measure.reference(gray)
        return [ImageOps.colorize(m, "#172622", "#c6f0c7") for m in both]

    book = HERE.parents[1] / "pointer/acknowledged/mac/trial-a.tar.xz"
    pair = readers()
    for obs in measure.packets(book)[0]:
        if 300 <= obs.frame < 420:
            with Image.open(BytesIO(obs.image)) as src:
                original = src.convert("RGB")
            gray = game_thumbnail(obs.image, 400).convert("L")
            yield "Keyboard Breakout", f"Game clock   {obs.elapsed_s:.1f} s", original, masks(pair, gray), "breakout"
    home = REPO / "site/word-history"
    case = json.loads((home / "readings.json").read_bytes())["cases"][3]
    assert case["app"] == "gnome-text-editor"
    x, y, w, h = case["field"]
    pair = readers()
    for i, row in enumerate(case["sequence"],1):
        path = home / "frames" / (row["image"] + ".png")
        assert digest(path.read_bytes()) == row["image"]
        with Image.open(path) as src:
            field = src.crop((x,y,x+w,y+h)).convert("RGBA")
        assert digest(field.tobytes()) == row["field_sha256"]
        yield "GNOME Text Editor", f"Recorded crop   {i} / {len(case['sequence'])}", field.convert("RGB"), masks(pair, field.convert("L")), "editors"


def render(kit, source, old, new, destination):
    data = json.loads((HERE / "mac.json").read_bytes())["cases"]
    destination.parent.mkdir(parents=True, exist_ok=True)
    args = ["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}",
            "-r","20","-i","pipe:0","-an","-c:v","libx264","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as proc:
        for label, clock, photo, pair, key in originals(kit, source, old, new):
            canvas = Image.new("RGB",(W,H),PAPER)
            d = ImageDraw.Draw(canvas)
            d.text((32,20), "The same outline, with less CPU", fill=INK, font=font(39,True))
            d.text((34,80),label,fill=GREEN,font=font(24,True))
            d.text((1086,85),clock,fill=SUB,font=font(18),anchor="ra")
            for x,title,image in zip((34,401,768),("Camera","Previous reader","Revised reader"),(photo,*pair),strict=True):
                d.text((x,140),title,fill=INK,font=font(22,True))
                size = (320,240)
                d.rectangle((x,181,x+size[0],421),fill="#e3e8e1")
                scale = min(size[0]/image.width,size[1]/image.height)
                view = image.resize((max(1,round(image.width*scale)),max(1,round(image.height*scale))),
                                    Image.Resampling.NEAREST if key=="editors" else Image.Resampling.LANCZOS)
                canvas.paste(view,(x+(size[0]-view.width)//2,181+(size[1]-view.height)//2))
            result=data[key]
            old_time,new_time=(result["reader"]["median_ms"][name] for name in ("before","after"))
            row = (f"Breakout reader CPU   {old_time:.1f} → {new_time:.1f} ms" if key=="breakout"
                   else f"Text-editor reader CPU   {old_time:.2f} → {new_time:.2f} ms")
            d.text((34,450), row, fill=GREEN,font=font(31,True))
            note=("All 298 reads in one 30-second recording. Both players made the same 149 moves." if key=="breakout"
                  else "All 165 reads across Mousepad and GNOME Text Editor. Every outline matched.")
            d.text((34,505),note,fill=INK,font=font(21))
            d.text((34,549),"Mac CPU time, median of seven runs",fill=SUB,font=font(17))
            for _ in range(4):
                proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    render(*(Path(s).resolve() for s in sys.argv[1:]))
