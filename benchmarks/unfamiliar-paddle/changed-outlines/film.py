"""Show the two original games and the tiles the compiled reader actually recalculated."""
import argparse
from functools import lru_cache
from io import BytesIO
import lzma
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import patch

import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

from measure import HERE, packets, reference, source_path

FPS, WIDTH, HEIGHT = 20, 1120, 620
PAPER, INK, GRAY, GREEN = "#f5f3eb", "#172c28", "#495b55", "#08614b"


@lru_cache
def face(size, bold=False):
    return ImageFont.truetype(str(HERE.parents[2]/"site/fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


def field(gray, prior):
    pixels = np.asarray(gray)
    changed = None if prior is None else pixels != prior
    region = np.zeros(pixels.shape, dtype=bool)
    for y in range(0, gray.height, 8):
        for x in range(0, gray.width, 32):
            if changed is None or np.any(changed[max(0,y-1):y+9,max(0,x-1):x+33]):
                region[y:y+8,x:x+32] = True
    return region


def capture(archive, game, first):
    from agent import Agent, game_thumbnail
    from change_scan import ContrastOutline

    rows, catalog = packets(archive)
    player, cards = Agent(), []
    native = ContrastOutline.read
    prior = None
    for obs in rows:
        active = first <= obs.frame < first+120
        if obs.frame >= first+120:
            break
        calls = []
        def record(reader, gray, threshold):
            nonlocal prior
            mask = native(reader,gray,threshold)
            if active and not calls:
                source = game_thumbnail(obs.image,400).convert("L")
                rotated = game=="Pong"
                if rotated:
                    source=source.transpose(Image.Transpose.TRANSPOSE)
                assert source.tobytes()==gray.tobytes() and mask.tobytes()==reference(gray)
                region=field(gray,prior)
                assert int(region.sum())==reader.updated
                edges=np.asarray(mask)!=0
                visual=np.zeros((*edges.shape,3),dtype=np.uint8)
                visual[:]=(33,42,42)
                visual[edges]=(203,215,203)
                visual[region]=(29,93,76)
                visual[region & edges]=(177,255,107)
                painted=Image.fromarray(visual)
                if rotated:
                    painted=painted.transpose(Image.Transpose.TRANSPOSE)
                with Image.open(BytesIO(obs.image)) as picture:
                    photo=picture.convert("RGB")
                cards.append((obs.frame,photo,painted,reader.updated,gray.width*gray.height))
            calls.append(True)
            prior=np.array(gray)
            return mask
        with patch.object(ContrastOutline,"read",record):
            player.step(obs,catalog)
    assert len(cards)==30
    return cards


def render(source,kit,archives,dest):
    source_path(source,kit)
    dest.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{WIDTH}x{HEIGHT}",
             "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-pix_fmt","yuv420p","-crf","18","-movflags","+faststart",str(dest)]
    with TemporaryDirectory() as cache, subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for game,case,start in (("Breakout","trial-a",300),("Pong","trial-b",104)):
            archive = Path(cache) / (case + ".tar")
            with lzma.open(archives/(case+".tar.xz"), "rb") as packed, archive.open("wb") as raw:
                shutil.copyfileobj(packed, raw)
            for tick,photo,painted,count,total in capture(archive,game,start):
                canvas=Image.new("RGB",(WIDTH,HEIGHT),PAPER)
                draw=ImageDraw.Draw(canvas)
                draw.text((32,19),f"{game}  /  What moved?",font=face(43,True),fill=INK)
                draw.text((33,84),"SDCP checked the pixels. Only the green tiles needed their edges measured again.",font=face(22),fill=GRAY)
                draw.text((34,143),"Original camera",font=face(25,True),fill=INK)
                draw.text((574,143),"Edges used by the player",font=face(25,True),fill=GREEN)
                for x,image in ((32,photo),(572,painted)):
                    draw.rounded_rectangle((x,188,x+515,500),radius=5,fill="#212a2a")
                    panel=ImageOps.contain(image,(506,307),method=Image.Resampling.NEAREST)
                    canvas.paste(panel,(x+(516-panel.width)//2,188+(312-panel.height)//2))
                draw.text((32,521),f"Full reader   {total:,} edge pixels",font=face(25,True),fill=INK)
                draw.text((572,521),f"SDCP   {count:,} edge pixels  ({count/total:.1%})",font=face(25,True),fill=GREEN)
                draw.text((32,574),f"Game clock {tick/20:.1f} s.   Both readers produced exactly the same outline.",font=face(20),fill=GRAY)
                for _ in range(4):
                    encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("FFmpeg failed")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","kit","archives","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    render(a.source,a.kit,a.archives,a.output)
