"""Render the original observations at their captured intervals. Requires FFmpeg and Pillow."""
import json
import subprocess
import tarfile
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from check import HERE, check, picture, read


def font(size):
    return ImageFont.load_default(size=size)


def frame(im, title, caption, seconds, detail, ref):
    canvas = Image.new("RGB", (896,550), "#152029")
    d = ImageDraw.Draw(canvas)
    d.text((20,15),title,font=font(29),fill="white")
    d.text((21,54),caption,font=font(20),fill="#e0ebee")
    canvas.paste(im.resize((445,430),Image.Resampling.NEAREST),(20,96))
    canvas.paste(im.crop(detail).resize((370,300),Image.Resampling.NEAREST),(500,132))
    d.text((500,95),"Landmark detail",font=font(19),fill="#ecf2f4")
    d.text((500,448),ref,font=font(17),fill="#ade8d0")
    d.text((500,483),f"{seconds:.2f} seconds",font=font(17),fill="#b6c8d4")
    return canvas


def render():
    result = check()
    with tempfile.TemporaryDirectory() as temp, tarfile.open(HERE/"originals.tar.gz") as tape:
        temp = Path(temp)
        timeline = []
        for mode in ("jump-one","ladder-settled"):
            data = json.loads(read(tape,mode+".json"))
            rows = data["rows"][1:]
            clock = "ns" if mode == "jump-one" else "observed_ns"
            start = rows[0][clock]
            for i,r in enumerate(rows):
                im = picture(tape,r["file"])
                seconds = (r[clock]-start)/1e9
                if mode == "jump-one":
                    h = result[mode]["frames"][i+1]
                    title = "Magadeath   /   Jump"
                    message = "SDCP pressed Space once. Watch the two walls rise back into place."
                    ref = f"Near wall  {h['near']-113:+} px       Far wall  {h['far']-135:+} px"
                    detail = (1,103,94,178)
                else:
                    rail = result[mode]["ranges"][i+1][0]
                    title = "Magadeath   /   Find the ladder again"
                    message = ("Starting view","One step left","First correction to the right","Second correction to the right","Controls released")[i]
                    ref = f"Left rail at pixel {rail}       Start  65"
                    detail = (49,118,114,171)
                out = frame(im,title,message,seconds,detail,ref)
                path = temp/f"frame-{len(timeline):03}.png"
                out.save(path)
                duration = (rows[i+1][clock]-r[clock])/1e9 if i+1<len(rows) else 1
                timeline.append((path,duration))
        manifest = temp/"frames.txt"
        manifest.write_text("".join(f"file '{p.name}'\nduration {length:.4f}\n" for p,length in timeline)
                            + f"file '{timeline[-1][0].name}'\n")
        subprocess.run(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","concat","-safe","0","-i",str(manifest),
                        "-vf","fps=25","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",
                        str(HERE/"replay.mp4")],check=True)


if __name__ == "__main__":
    render()
