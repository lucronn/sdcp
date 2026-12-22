"""Render real game pictures with an outline for each observed classifier call."""
from argparse import ArgumentParser
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image, ImageDraw

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from film import font
from referee import opening_bounds, rgb


def render(camera, trace, output):
    rows = json.loads(trace.read_bytes())
    by_frame = {row["frame"]: row for row in rows}
    total = {key: sum(len(row[key]) for row in rows) for key in ("original", "candidate")}
    shots = [(12, "Reading the opening board", 2.4),
             (128, "A large patch opens", 2.4),
             (356, "Four squares change", 2.4),
             (932, "The controls change below the board", 3.0),
             (944, "One square changes", 3.6),
             (1040, "Across the whole game", 3.4)]
    assert len(by_frame[932]["candidate"]) == 0 and len(by_frame[944]["candidate"]) == 1
    assert len(by_frame[128]["candidate"]) == 40 and len(by_frame[356]["candidate"]) == 4
    with tarfile.open(camera) as archive:
        first = archive.extractfile("pictures/" + rows[0]["jpeg"] + ".jpg").read()
        xs, ys = opening_bounds(rgb(first))
        left, top, right, bottom = xs[0], ys[0], xs[-1], ys[-1]
        # Preserve the original red heading above the board and controls below it.
        bounds = (left-3, top-50, right+4, bottom+60)
        panel_width = 444
        scale = panel_width / (bounds[2]-bounds[0])
        size = (panel_width, round((bounds[3]-bounds[1])*scale))
        fps, width, height = 5, 1000, 820
        args = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
                "-s",f"{width}x{height}","-r",str(fps),"-i","-","-an","-c:v","libx264",
                "-threads","1","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
        proc = subprocess.Popen(args, stdin=subprocess.PIPE)
        try:
            for frame, title, duration in shots:
                row = by_frame[frame]
                source = archive.extractfile("pictures/" + row["jpeg"] + ".jpg").read()
                with Image.open(BytesIO(source)) as im:
                    crop = im.convert("RGB").crop(bounds).resize(size, Image.Resampling.LANCZOS)
                out = Image.new("RGB",(width,height),"#101922")
                draw = ImageDraw.Draw(out)
                draw.text((34,22),title,font=font(38),fill="white")
                draw.text((36,75),f"Linux game replay   /   {frame/20:.1f} game seconds",font=font(20),fill="#adbecb")
                for x, side, name, color in ((36,"original","Full board reader","#ffbb74"),
                                            (520,"candidate","Reuse identical squares","#64e7c4")):
                    draw.text((x,116),name,font=font(25),fill=color)
                    out.paste(crop,(x,158))
                    if frame != 1040:
                        for idx in row[side]:
                            r,c = divmod(idx,len(xs)-1)
                            a = x + round((xs[c]-bounds[0])*scale)
                            b = 158 + round((ys[r]-bounds[1])*scale)
                            e = x + round((xs[c+1]-bounds[0])*scale)
                            f = 158 + round((ys[r+1]-bounds[1])*scale)
                            draw.rectangle((a+2,b+2,e-3,f-3),outline=color,width=2 if side=="original" else 4)
                        n = len(row[side])
                        label = f"{n} square{'s' if n != 1 else ''} read"
                    else:
                        label = f"{total[side]:,} square reads"
                    draw.text((x,722),label,font=font(32),fill=color)
                caption = (f"Same pictures and all {len(rows)} moves." if frame == 1040 else
                           "An outline marks a square the player read on this turn.")
                draw.text((36,778),caption,font=font(19),fill="#ccdae1")
                raw = out.tobytes()
                for _ in range(round(fps*duration)):
                    proc.stdin.write(raw)
        finally:
            proc.stdin.close()
            if proc.wait():
                raise RuntimeError("ffmpeg did not finish")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("camera", "trace", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    render(args.camera, args.trace, args.output)
