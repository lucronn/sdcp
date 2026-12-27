"""Render matching, original decision pictures from the March game."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont


def font(size, bold=False):
    paths = (["/System/Library/Fonts/HelveticaNeue.ttc","/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf"]
             if bold else ["/System/Library/Fonts/Helvetica.ttc","/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf"])
    path = next(p for p in paths if Path(p).exists())
    return ImageFont.truetype(path, size, index=1 if bold and path.endswith(".ttc") else 0)


def render(records, output):
    ledger=json.loads((records/"film-inputs.json").read_bytes())
    blob=subprocess.check_output(["zstd","-dc",records/"film-pictures.tar.zst"])
    with tarfile.open(fileobj=BytesIO(blob)) as originals:
        photos={f.name:originals.extractfile(f).read() for f in originals if f.isfile()}
    for key,photo in photos.items():
        assert sha256(photo).hexdigest()+".jpg"==key
    title,heading,label,copy=font(41,True),font(28,True),font(20,True),font(21)
    light,muted,accent="#EDF3EA","#AABAB9","#88E8BE"
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
                           "-r","20","-i","-","-an","-c:v","libx264","-preset","fast","-crf","18","-pix_fmt","yuv420p",
                           "-movflags","+faststart",str(output)],stdin=subprocess.PIPE) as ff:
        for row in ledger:
            frame=row["frame"]
            canvas=Image.new("RGB",(1280,720),"#101817")
            draw=ImageDraw.Draw(canvas)
            draw.text((32,22),"Buying the same generator",font=title,fill=light)
            draw.text((34,82),"Cavebots  /  first site on the March map",font=copy,fill=muted)
            draw.text((1245,51),f"{frame/20:.1f} s",font=heading,fill=accent,anchor="rm")
            for i,(key,name) in enumerate((("selected","Selected notebook"),("trial","First visible offer"))):
                x=32+i*621
                reading=row[key]
                data=photos[reading["jpeg"]+".jpg"]
                image=Image.open(BytesIO(data)).convert("RGB")
                assert image.size==(1600,900)
                draw.text((x,128),name,font=heading,fill=light)
                # The original tooltip stays beside the mine, shown at the same scale on both sides.
                canvas.paste(image.crop((418,285,1242,708)).resize((594,305),Image.Resampling.LANCZOS),(x,178))
                draw.rectangle((x,488,x+593,556),fill="#162321")
                canvas.paste(image.crop((1081,818,1330,895)).resize((200,62),Image.Resampling.LANCZOS),(x+4,491))
                draw.text((x+578,524),reading["event"],font=label,fill=accent if reading["paid"] else light,anchor="rm")
            draw.line((32,600,1248,600),fill="#39504D",width=2)
            if frame<316: caption="Both players approach the same construction site."
            elif frame<320: caption="Both move the pointer to the site."
            elif frame<328: caption="The generator costs one iron and six stone. The trial presses Q."
            elif frame<332: caption="The trial has paid. The selected player still has eight stone."
            elif frame<340: caption="The selected player presses Q at 16.6 seconds."
            else: caption="Both paid six stone. The trial’s payment appeared 0.60 seconds earlier."
            draw.text((32,623),caption,font=copy,fill=light)
            draw.text((32,675),"Original decision pictures  /  ¼ speed",font=font(16),fill=muted)
            pixels=canvas.tobytes()
            for _ in range(16):
                ff.stdin.write(pixels)
        ff.stdin.close()
        if ff.wait():
            raise RuntimeError("Video encoder failed")


if __name__=="__main__":
    render(*map(Path,sys.argv[1:]))
