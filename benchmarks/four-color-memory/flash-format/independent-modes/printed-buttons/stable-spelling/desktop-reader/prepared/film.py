"""Compare actual choices on one browser image and both new games on their native clocks."""
from hashlib import sha256
from io import BytesIO
from pathlib import Path
from runpy import run_path
import subprocess
import sys
from zipfile import ZipFile
from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
helpers = run_path(str(HERE.parents[2] / "word-shapes/other-button/film.py"))
read, text, frames, photo = (helpers[n] for n in ("read", "text", "frames", "photo"))
SIZE, FPS = helpers["SIZE"], helpers["FPS"]
INK, PAPER, GREEN, GRAY = (helpers[n] for n in ("INK", "PAPER", "GREEN", "GRAY"))


def render(cameras, output):
    pair = read(HERE/"public-mac-game.json")["serif"]
    panel = read(HERE.parent/"fresh-panel.json")
    fixture, = [c for c in panel["cases"] if c["requested"]=="Read Later" and c["expected"] is not None]
    assert fixture["previous"]["point"] is None and fixture["trial"]["correct"]
    with ZipFile(HERE.parent/"fresh-pictures.zip") as archive:
        jpg=archive.read(fixture["camera"]+".jpg")
        assert sha256(jpg).hexdigest()==fixture["camera"]
        with Image.open(BytesIO(jpg)) as frame:
            crops=[frame.crop(tuple(box)).resize((444,108),Image.Resampling.LANCZOS) for box in fixture["boxes"]]
    assert pair["previous"]["opening"]==pair["trial"]["opening"] and pair["previous"]["seed"]==pair["trial"]["seed"]
    assert pair["previous"]["rounds"]==0 and pair["trial"]["rounds"]>=3
    roles=("previous","trial")
    feeds={role:frames(cameras/role) for role in roles}
    assert all(sorted(feed)==list(range(1,597)) for feed in feeds.values())
    output.parent.mkdir(parents=True,exist_ok=True)
    command=["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pixel_format","rgb24","-video_size","1120x632",
             "-framerate",str(FPS),"-i","pipe:","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        for index in range(17*FPS):
            now=index/FPS
            frame=Image.new("RGB",SIZE,PAPER)
            pen=ImageDraw.Draw(frame)
            if now < 5:
                text(pen,(42,31),"Find “Read Later”.",49,True)
                text(pen,(44,113),"Both notebooks received these same button pixels.",27,color=GRAY)
                for j,crop in enumerate(crops):
                    x=46+540*j
                    frame.paste(crop,(x,218))
                    if now>=1.7 and j==fixture["expected"]:
                        pen.rounded_rectangle((x-6,212,x+450,332),radius=11,outline=GREEN,width=6)
                if now>=1.7:
                    text(pen,(45,390),"Earlier reader",25,True)
                    text(pen,(45,438),"Waited",38,color=GRAY)
                    text(pen,(586,390),"With desktop OCR",25,True)
                    text(pen,(586,438),"Chose “Read Later”",36,True,color=GREEN)
                text(pen,(44,555),"12 new targets     2 found → 10 found",27,True)
                text(pen,(605,557),"12 absent or duplicate     0 wrong clicks",23)
            else:
                tick=(min(107,1+int((now-5)*20)) if now < 10.3 else
                      min(596,513+int((now-10.3)*20)))
                text(pen,(32,18),"Two notebooks. The same game menu.",39,True)
                text(pen,(34,82),f"Game clock    {tick/20:.2f} seconds",23,color=GRAY)
                for j,role in enumerate(roles):
                    x=30+550*j
                    text(pen,(x,140),("Earlier download","Prepared desktop reader")[j],26,True)
                    frame.paste(photo(cameras/role,feeds[role][tick],(510,331)),(x,191))
                    complete=sum(row["completed"] and row["last"]<tick for row in pair[role]["camera"]["rounds"])
                    text(pen,(x,540),f"{complete} completed rounds",28,True,color=GREEN if j else GRAY)
            proc.stdin.write(frame.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("The encoder did not complete the comparison")


if __name__=="__main__":
    render(*(Path(s).resolve() for s in sys.argv[1:]))
