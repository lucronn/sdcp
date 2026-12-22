"""Render simultaneous original August practice cameras through the first photographed walk."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

def load_frames(path):
    return {round(s*20):key for packet in json.loads((path/"pictures.json").read_bytes()) for s,key in packet["recent"]}

def make(originals, output, font_path, measurement):
    floor = measurement["first_three_floor_pictures"][0]["frame"]
    walk = measurement["first_photographed_approach_after_floor"]
    start = round(walk["start_seconds"]*20)
    end = round(walk["finish_seconds"]*20)
    frames = list(range(2, min(end+65,1197)))
    if len(frames)>400:
        selected=set(range(2,62))|set(range(max(2,floor-30),floor+45))|set(range(max(2,start-52),end+65))
        frames=[f for f in frames if f in selected]
    paths=[originals/name for name in ("strip-f","lookout-f")]
    recordings=[load_frames(path) for path in paths]
    title, label, small=[ImageFont.truetype(str(font_path),size) for size in (32,23,19)]
    args=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1120x690","-r","20",
          "-i","-","-an","-c:v","libx264","-crf","19","-threads","2","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for frame in frames:
            card=Image.new("RGB",(1120,690),"#15202b")
            draw=ImageDraw.Draw(card)
            draw.text((20,12),"Two players start facing the same wall",font=title,fill="white")
            draw.text((1100,23),f"{frame/20:.2f} s",font=label,fill="white",anchor="rt")
            for i,(path,history) in enumerate(zip(paths,recordings,strict=True)):
                x=20+i*550
                draw.text((x,63),["Earlier player","Looks for a passage"][i],font=label,fill="#a9dbde")
                if frame in history:
                    with Image.open(path/"pictures"/(history[frame]+".jpg")) as raw:
                        image=raw.crop((200,80,800,680)).resize((530,530),Image.Resampling.LANCZOS)
                    card.paste(image,(x,98))
                else:
                    draw.text((x+30,340),"No picture delivered",font=small,fill="white")
            status = (f"The same wall grows from {walk['before_height']:.0f} to {walk['after_height']:.0f} pixels." if frame>=end
                      else "Forward control acknowledged." if frame>=walk["ack_frame"]
                      else "Floor appears as the player turns." if frame>=floor
                      else "Neither player can see the floor yet.")
            draw.text((20,646),status,font=small,fill="white")
            encoder.stdin.write(card.tobytes())
        encoder.stdin.close()
        if encoder.wait(): raise RuntimeError("ffmpeg failed")

if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("originals","output","font","measurement"):cli.add_argument(field,type=Path)
    args=cli.parse_args()
    make(args.originals,args.output,args.font,json.loads(args.measurement.read_bytes()))
