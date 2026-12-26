"""Render synchronized original cameras with the acknowledged key and pictured outcome."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw

from compare import inspect, read
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
from movie import label_font, pictures
from score import photograph, near_point

SIZE=(1120,710)
PAPER,INK,MUTED,ACCENT = "#f7f5ed","#21352c","#4a6056","#166b45"


class Camera:
    def __init__(self, root, role):
        self.folder = root/("both-"+role)/"game"
        self.ticks = pictures(self.folder)
        self.result = inspect(self.folder,"both",role)
        self.inputs = {}
        previous = None
        for line in (self.folder/"turns.jsonl").read_bytes().splitlines():
            row = json.loads(line)
            if previous is not None and previous["tool"] == "press_key":
                self.inputs[row["frame"]] = previous["key"][5:], previous["image_sha256"]
            previous = row

    @lru_cache(maxsize=256)
    def state(self, key):
        return photograph(self.folder/"pictures"/(key+".jpg"),key)

    @lru_cache(maxsize=256)
    def board(self,key):
        with Image.open(self.folder/"pictures"/(key+".jpg")) as image:
            return image.crop((219,56,986,823)).resize((395,395),Image.Resampling.LANCZOS)

    def at(self, tick):
        key=self.ticks[tick].stem
        view=self.state(key)
        if view.get("won"):
            return key, "4 of 4 parked", "Won at %.1f s" % self.result["win"]["seconds"]
        parked=f"{len(view['green'])} of 4 parked"
        if tick not in self.inputs:
            return key, parked, "Starting position" if tick<=4 else ""
        physical,before = self.inputs[tick]
        old = self.state(before)["player"]
        pos = view["player"]
        if near_point(old,pos):
            motion="stayed put"
        elif abs(old[0]-pos[0]) > abs(old[1]-pos[1]):
            motion="moved left" if pos[0]<old[0] else "moved right"
        else:
            motion="moved up" if pos[1]<old[1] else "moved down"
        return key, parked, f"{physical} key  /  {motion}"


def render(root, movie, receipt):
    cameras = [Camera(root,role) for role in ("selected","candidate")]
    assert cameras[0].result["opening"]==cameras[1].result["opening"]
    win=cameras[1].result["win"]
    takeaways=[f'{cameras[0].result["stationary_keys"]} presses left the player in place.',
               f'The revised player parked all four in {win["seconds"]:.1f} s.']
    ffmpeg=["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1120x710",
            "-r","20","-i","-","-an","-c:v","libx264","-crf","19","-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    movie.parent.mkdir(exist_ok=True,parents=True)
    fonts={k:label_font(*v) for k,v in dict(title=(36,True),heading=(26,True),text=(22,False),note=(19,False)).items()}
    schedule=[(1,50)]+[(tick,12 if tick<=40 else 5) for tick in range(8,round(win["seconds"]*20)+5,4)]+[(596,65)]
    cuts=[]
    with subprocess.Popen(ffmpeg,stdin=subprocess.PIPE) as proc:
        for tick,repeat in schedule:
            image=Image.new("RGB",SIZE,PAPER)
            draw=ImageDraw.Draw(image)
            draw.text((31,21),"When the Down key moves you up",font=fonts["title"],fill=INK)
            draw.text((32,75),"Same warehouse. Both axes reversed. The player gets the usual arrow-key instructions.",font=fonts["text"],fill=MUTED)
            draw.line((560,133,560,611),fill="#c8cec5",width=2)
            cuts.append(dict(tick=tick,video_frames=repeat,panels=[]))
            for i,cam in enumerate(cameras):
                key,parked,movement=cam.at(tick)
                center=280+i*560
                draw.text((center,125),("Released player","Revised player")[i],anchor="mt",font=fonts["heading"],fill=INK)
                image.paste(cam.board(key),(center-198,169))
                draw.text((center,574),movement,anchor="mt",font=fonts["heading"],fill=ACCENT if i else INK)
                draw.text((center,612),parked,anchor="mt",font=fonts["note"],fill=MUTED)
                cuts[-1]["panels"].append(dict(picture=key,parked=parked,action=movement))
            draw.line((31,647,1089,647),fill="#c8cec5",width=2)
            draw.text((32,664),f"Game clock   {tick/20:.2f} s",font=fonts["text"],fill=INK)
            caption = "A yellow crate turns green on its target." if tick==1 else (
                takeaways[0]+"  "+takeaways[1] if tick==596 else "The blue circle shows where the character actually went.")
            draw.text((1086,666),caption,anchor="rt",font=fonts["note"],fill=MUTED)
            proc.stdin.write(image.tobytes()*repeat)
        proc.stdin.close()
        assert proc.wait()==0
    receipt.write_text(json.dumps(dict(sha256=sha256(movie.read_bytes()).hexdigest(),frames=cuts),indent=2)+"\n")


if __name__ == "__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("root","movie","receipt"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.root,a.movie,a.receipt)
