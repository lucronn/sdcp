"""Show the held-out lookup at six times its measured duration, using its verified original JPEG."""

from argparse import ArgumentParser
import gzip
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from camera_stream import frame_at

BG, FG, MUTED, PANEL = "#10181f", "#f1f4f6", "#aebbc5", "#202d37"
COLORS = ("#a8caff", "#8adbb1")
FONTS = ["/System/Library/Fonts/Supplemental/Arial.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"]
BOLD = ["/System/Library/Fonts/Supplemental/Arial Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]


def font(px, bold=False):
    name = next(path for path in (BOLD if bold else FONTS) if Path(path).exists())
    return ImageFont.truetype(name, px)


def make(archive, results, out):
    case = json.loads(results.read_bytes())["cases"]["nov17"]
    with gzip.open(archive / "turns.jsonl.gz", "rt") as log:
        row, raw = frame_at(archive / "decisions.zst", map(json.loads, log), case["target_frame"])
    assert row["image_sha256"] == case["target_sha256"]
    picture = Image.open(BytesIO(raw)).convert("RGB")
    picture.thumbnail((545, 330), Image.Resampling.LANCZOS)
    before, after = (case["median_ms"][key] for key in ("original", "seekable"))
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg","-y","-v","error","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
               "-r","24","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19",
               "-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    labels = ["Original recording", "Indexed recording"]
    with subprocess.Popen(command, stdin=subprocess.PIPE) as encoder:
        def render(t):
            im = Image.new("RGB",(1280,720),BG)
            d = ImageDraw.Draw(im)
            d.text((44,25), "Find one picture in a four-minute game", font=font(44,True), fill=FG)
            d.text((45,91), f"November 17 maze   ·   Jump to {row['seconds']:.1f} game seconds",
                   font=font(24),fill=MUTED)
            for i, limit in enumerate((before,after)):
                x=45+610*i
                d.rounded_rectangle((x,154,x+577,586),radius=12,fill=PANEL)
                d.text((x+17,166),labels[i],font=font(29,True),fill=COLORS[i])
                if t>=limit:
                    im.paste(picture,(x+(577-picture.width)//2,216))
                else:
                    d.text((x+144,359),"Reading the replay…",font=font(26),fill=MUTED)
                if t>=limit:
                    d.text((x+17,544),f"Verified   {limit:.0f} ms",font=font(26,True),fill=COLORS[i])
            d.text((46,620),"Both commands returned the same original JPEG.",font=font(28,True),fill=FG)
            d.text((47,671),"Mac command wall time, median of four pairs. Timing shown at 1/6 speed.",
                   font=font(22),fill=MUTED)
            return im

        first = render(-1).tobytes()
        for _ in range(28):
            encoder.stdin.write(first)
        for frame in range(int(before*6/1000*24)+2):
            encoder.stdin.write(render(frame*1000/24/6).tobytes())
        final = render(before+1).tobytes()
        for _ in range(61):
            encoder.stdin.write(final)
        im=Image.new("RGB",(1280,720),BG); d=ImageDraw.Draw(im)
        d.text((46,57),"What changed on disk?",fill=FG,font=font(50,True))
        d.text((47,151),"Previously, the reader started at the beginning of the game.",fill=MUTED,font=font(28))
        d.text((47,208),"Now it opens the block containing the requested picture.",fill=FG,font=font(30,True))
        for i,key in enumerate(("original","seekable")):
            x=47+i*608
            d.rounded_rectangle((x,327,x+550,517),radius=12,fill=PANEL)
            d.text((x+24,351),labels[i],fill=COLORS[i],font=font(27,True))
            d.text((x+23,408),f"{case['sizes'][key]/1e6:.1f} MB",fill=FG,font=font(54,True))
        d.text((48,605),f"All {case['decisions']:,} original pictures passed the existing replay verifier.",
               fill=FG,font=font(28))
        data=im.tobytes()
        for _ in range(90):encoder.stdin.write(data)
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError("Replay video encoding failed")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("archive","results","out"): cli.add_argument(name,type=Path)
    a=cli.parse_args()
    make(a.archive,a.results,a.out)
