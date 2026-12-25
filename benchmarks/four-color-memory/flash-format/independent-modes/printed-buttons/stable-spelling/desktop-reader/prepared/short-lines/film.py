"""Show both original Ubuntu cameras and their capture and delivery of frame 8."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
SHARED = run_path(str(HERE.parents[3] / "word-shapes/other-button/film.py"))
read, text, index = (SHARED[k] for k in ("read","text","frames"))
PAPER, INK, GREEN, GRAY = (SHARED[k] for k in ("PAPER","INK","GREEN","GRAY"))
ROLES = ("previous","trial")


@lru_cache(maxsize=60)
def picture(path, size):
    if sha256(path.read_bytes()).hexdigest() != path.stem:
        raise ValueError("Camera picture digest differs")
    with Image.open(path) as im:
        return im.convert("RGB").resize(size,Image.Resampling.LANCZOS)


def delivered(folder):
    bench=next(p for p in HERE.parents if p.name=="benchmarks")
    sys.path.insert(0,str(bench/"unfamiliar-paddle"))
    from camera_replay import verified_pictures
    from kaggle_evaluation.core.relay import Client
    return verified_pictures(folder,20,Client().serialize_request)


def render(root, output):
    pair = read(HERE/"ubuntu-games.json")["serif"]
    previous, trial = (pair[r] for r in ROLES)
    assert previous["seed"]==trial["seed"] and previous["opening"]==trial["opening"]
    assert previous["camera"]["missing_decisions"]==[8] and previous["rounds"]==6
    assert trial["pictures"]==596 and trial["rounds"]>=3
    feeds = {role:delivered(root/role) for role in ROLES}
    assert all(sorted(feed)==list(range(1,597)) for feed in feeds.values())
    replies = {role:round(pair[role]["first_reply_ms"]) for role in ROLES}
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd = ["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x632",
           "-r","20","-i","pipe:","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p",
           "-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as encoder:
        for n in range(260):
            seconds=n/20
            frame=Image.new("RGB",(1120,632),PAPER)
            draw=ImageDraw.Draw(frame)
            if seconds<3.5:
                tick=4
                text(draw,(36,19),"Same game. Same opening click.",42,True)
                text(draw,(38,83),"Ubuntu  ·  both notebooks received frame 4",24,color=GRAY)
            elif seconds<7.5:
                tick=8
                text(draw,(36,19),"When did picture 8 arrive?",42,True)
                text(draw,(38,83),"Frame 8  ·  0.40 seconds on the game clock",24,color=GRAY)
            else:
                tick=min(596,490+int((seconds-7.5)*20))
                text(draw,(36,19),"The final seconds of both runs",42,True)
                text(draw,(38,83),f"Game clock  {tick/20:.2f} seconds",24,color=GRAY)
            for i,role in enumerate(ROLES):
                x=28+554*i
                text(draw,(x,143),("Default English reader","One-thread English reader")[i],26,True)
                captured=feeds[role][tick]
                path=root/role/"pictures"/(captured["jpeg"]+".jpg")
                frame.paste(picture(path,(510,330)),(x,191))
                if seconds<3.5:
                    caption=f"Opening reply in {replies[role]} ms"
                elif seconds<7.5:
                    caption=f"Picture 8 arrived on decision {captured['received']}"
                else:
                    caption=f"{pair[role]['pictures']} of 596 pictures received"
                text(draw,(x,545),caption,24,True,color=GREEN if i else INK)
            encoder.stdin.write(frame.tobytes())
        encoder.stdin.close()
        if encoder.wait()!=0:
            raise RuntimeError("Video encoding failed")


if __name__=="__main__":
    render(*(Path(p).resolve() for p in sys.argv[1:]))
