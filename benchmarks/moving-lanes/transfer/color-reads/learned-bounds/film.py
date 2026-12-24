"""Render the September camera beside the player’s readings of the same delivered frames."""
import argparse
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[4] / "site/fonts"
BG, FG, MUTED = "#f6f5ee", "#152a21", "#526459"
FPS = 20
START, FINISH = 765, 915


@lru_cache
def face(size, bold):
    file = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS / file), size)


def text(d, pos, value, size, bold=False, fill=FG):
    d.text(pos, value, font=face(size,bold), fill=fill, anchor="lt")


def map_image(court, board, spans):
    left, top, right, bottom = court.bounds
    im = Image.new("RGB",(right-left,bottom-top),"#1a2f31")
    ink = ImageDraw.Draw(im)
    if board is None:
        return im
    for row, cy in enumerate(court.ys):
        y = int(cy)
        h = max(2,int(.31 * board.pitch))
        if row == 0:
            for a,b in board.goals:
                ink.rectangle((a,y-h,b-1,y+h),fill="#c4e3ac")
        elif board.banks[row]:
            ink.rectangle((0,y-h,im.width-1,y+h),fill="#647871")
        else:
            for a,b in spans(board.strips[row] & board.visible[row]):
                ink.rectangle((a,y-h,b-1,y+h),fill="#afdcce" if row<board.divider else "#f49e70")
    x,y=round(board.x),int(court.ys[board.row])
    r=max(3,int(.26*board.pitch))
    ink.ellipse((x-r,y-r,x+r,y+r),fill="#fdf796",outline="#222b24",width=1)
    return im


def film(source, game, movie, still):
    sys.path.insert(0,str(source))
    from moving_lanes import PaintedCourt, half_image, runs
    packets = json.loads((game/"pictures.json").read_bytes())
    moves = {r["frame"]:r for r in map(json.loads,(game/"turns.jsonl").read_bytes().splitlines())}
    measurement = json.loads((HERE/"live.json").read_bytes())
    assert measurement["comparison"]["pictures"]["matched"] == 1796
    score, = measurement["trial"]["changes"]
    assert score["frame"] == 904 and score["bays"] == [5]
    frames = {}
    for row in packets:
        for seconds,key in row["recent"]:
            frames[round(seconds*FPS)]=key
        frames[row["frame"]]=row["image"]

    @lru_cache(maxsize=16)
    def camera(key):
        data=(game/"pictures"/(key+".jpg")).read_bytes()
        assert sha256(data).hexdigest()==key
        return data

    court=None
    for row in packets:
        court=PaintedCourt.calibrate(half_image(camera(row["recent"][0][1])),half_image(camera(row["image"])))
        if court is not None:
            break
    assert court is not None
    crop=tuple(2*v for v in court.bounds)
    target=(550, round(550*(crop[3]-crop[1])/(crop[2]-crop[0])))
    assert target[1] <= 420

    @lru_cache(maxsize=4)
    def reading(tick):
        board = court.read(half_image(camera(frames[tick])))
        return map_image(court, board, runs).resize(target,Image.Resampling.NEAREST), board is not None

    def card(tick, freeze=False):
        out=Image.new("RGB",(1280,720),BG)
        draw=ImageDraw.Draw(out)
        text(draw,(52,33),"What does the frog actually see?",48,True)
        text(draw,(54,103),"The camera runs at 20 frames a second. The player gets five turns.",24,fill=MUTED)
        text(draw,(55,161),"Game camera",31,True)
        text(draw,(673,161),"Last board the player read",31,True)
        image=Image.open(BytesIO(camera(frames[tick]))).crop(crop).convert("RGB").resize(target,Image.Resampling.LANCZOS)
        opt,available=reading(tick-tick%4)
        top=219+(398-target[1])//2
        out.paste(image,(55,top));out.paste(opt,(674,top))
        if not available:
            text(draw,(745,top+target[1]//2-10),"No reliable frog position",24,True,fill="#eff3de")
        action = moves[tick-tick%4]
        key=action["params"].get("key")
        command={"ArrowUp":"up","ArrowDown":"down","ArrowLeft":"left","ArrowRight":"right"}.get(key,key)
        text(draw,(55,625),f"{tick/FPS:.2f} s",29,True)
        if freeze or tick>=score["frame"]:
            text(draw,(202,627),"Both players got one frog home at 45.2 seconds.",26,True)
        else:
            text(draw,(202,627),"Pressed "+command if command else "Waited",26,True)
        text(draw,(55,682),"The player learned these colors from the opening pictures.",19,fill=MUTED)
        for x,color,label in ((685,"#e2cd50","Frog"),(794,"#78baaa","Platform"),(932,"#dc8054","Car"),(1023,"#97b87e","Open bay")):
            draw.ellipse((x,209,x+12,221),fill=color);text(draw,(x+20,206),label,17)
        return out

    args=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
          "-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","fast","-crf","19",
          "-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as stream:
        for tick in range(START,FINISH+1):
            out=card(tick)
            if tick==870: out.save(still)
            stream.stdin.write(out.tobytes())
        end=card(FINISH,True).tobytes()
        for _ in range(2*FPS):stream.stdin.write(end)
        stream.stdin.close()
        if stream.wait():raise RuntimeError("Video encoder failed")


if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ("source","camera","movie","still"):
        parser.add_argument(key,type=Path)
    args=parser.parse_args()
    film(args.source.resolve(),args.camera.resolve(),args.movie,args.still)
