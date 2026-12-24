"""Render the original before, during and after pictures with their observed times."""
import argparse
from bisect import bisect_right
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from verify import HERE, SITE, camera_images, editor_fields

INK, PAPER, LINE = "#142822", "#f5f4ec", "#c9d2c9"
GREEN, ORANGE = "#126146", "#96390f"
W,H,FPS = 1200,680,24


def font(size,bold=False):
    return ImageFont.truetype(str(SITE/"fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def panel(canvas, image, cx, cy, w, h):
    factor = min(w/image.width,h/image.height)
    size = round(image.width*factor),round(image.height*factor)
    tile = image.convert("RGB").resize(size,Image.Resampling.NEAREST)
    canvas.paste(tile,(cx-size[0]//2,cy-size[1]//2))


def segments():
    results = json.loads((HERE/"results.json").read_bytes())
    region = next(r for r in results["games"]["Frogger"]["regions"] if (r["column"],r["row"])==(8,5))
    frog = [(n,t,im.crop(region["box"])) for n,t,im in camera_images(SITE/"camera-replay")]
    _,editor = next((c,f) for c,f in editor_fields() if c["word"]=="orbit")
    word = next(r for r in results["editors"] if r["field"]=="orbit")
    return [("A car crossed this patch of road.","Frogger",frog,region),
            ("This word changed, then came back.","GNOME Text Editor",editor,word)]


def scene(title, app, frames, result, play):
    times=[(t-frames[0][1])/1e9 for _,t,_ in frames]
    i=max(0,bisect_right(times,play)-1)
    frame,_,im=frames[i]
    painter=Image.new("RGB",(W,H),PAPER)
    draw=ImageDraw.Draw(painter)
    draw.text((38,22),app,fill=GREEN,font=font(24,True))
    draw.text((36,54),title,fill=INK,font=font(49,True))
    draw.line((38,133,1162,133),fill=LINE,width=2)
    draw.text((38,153),"Before and after",fill=INK,font=font(29,True))
    draw.text((620,153),"What appeared in between",fill=INK,font=font(29,True))
    draw.line((578,153,578,539),fill=LINE,width=2)
    for x,shot,tag in ((38,frames[0],"Before"),(304,frames[-1],"After")):
        draw.rounded_rectangle((x,210,x+241,450),radius=9,fill="white",outline=LINE,width=2)
        panel(painter,shot[2],x+121,330,218,216)
        draw.text((x,462),f"{tag}  ·  frame {shot[0]}",fill=INK,font=font(20))
    draw.rounded_rectangle((620,210,1158,450),radius=9,fill="white",outline=LINE,width=2)
    panel(painter,im,889,330,420,221)
    phase="Original pixels" if frame<result["changed"] else "Different pixels" if frame<result["returned"] else "Original pixels returned"
    draw.text((620,462),f"{phase}  ·  frame {frame}",fill=ORANGE if phase=="Different pixels" else GREEN,font=font(22,True))
    draw.text((38,548),"The two screenshots match exactly.",fill=INK,font=font(26,True))
    duration=f'{result["away_ms"]:.0f} ms'
    if frame>=result["returned"]:
        msg=f"SDCP measured {duration} between the change and its return."
    elif frame>=result["changed"]:
        msg="SDCP saw the change. The original pixels have yet to return."
    else:
        msg="SDCP compares the selected area at each recorded update."
    draw.text((38,588),msg,fill=GREEN,font=font(25))
    draw.text((38,636),"Original camera footage, slowed down. The watch returned frame numbers and times, with zero images.",
              fill="#425b51",font=font(19))
    return painter


def render(path,still):
    path.parent.mkdir(exist_ok=True,parents=True)
    with subprocess.Popen(["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
                           "-video_size",f"{W}x{H}","-framerate",str(FPS),"-i","pipe:0","-an","-c:v","libx264",
                           "-preset","fast","-crf","19","-pix_fmt","yuv420p","-movflags","+faststart",str(path)],
                          stdin=subprocess.PIPE) as encoder:
        for idx,(title,app,frames,row) in enumerate(segments()):
            source_seconds=(frames[-1][1]-frames[0][1])/1e9
            for j in range(8*FPS):
                play=max(0,min(1,(j/FPS-.65)/5.6))*source_seconds
                image=scene(title,app,frames,row,play)
                if idx==0 and j==round(FPS*4.35):
                    image.save(still)
                encoder.stdin.write(image.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed")


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("output",type=Path)
    cli.add_argument("--still",type=Path,default=HERE/"comparison.png")
    args=cli.parse_args()
    render(args.output,args.still)
