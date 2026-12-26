"""Show the original November 20 turns beside the trial reconstructed from its difference."""
from argparse import ArgumentParser
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[1]
SHORT = TEN.parents[2] / "maze-reserves/short-crossing"
sys.path[:0] = [str(SHORT), str(TEN)]
from audit import ledger
from camera_stream import frame_at

style = run_path(str(SHORT / "film.py"))
scene, panel, crop, font = (style[k] for k in ("scene", "panel", "crop", "font"))
BLUE, GREEN, WHITE, DIM = "#a9c7ff", "#84e0ae", "#f4f6ef", "#b5c4cb"


def mb(value):
    return f"{value / 1_000_000:.1f} MB"


def render(original, restored, results, out):
    local = results["cases"]["mac-short"]
    original_pair = original / "games"
    rows = {role: ledger(original_pair / role) for role in ("parent","trial")}
    by_frame = {role:{r["frame"]:r for r in turns} for role,turns in rows.items()}
    recovered = restored / "games/trial/decisions.zst"
    start, end = 1564, 1668
    pins = json.loads((HERE / "mac-short-index.json").read_bytes())
    sources = pins["pairs"]["mac-diagnostic"]
    full = pins["files"][sources["parent-decisions.zst"]]["bytes"]
    virtual = pins["virtual"][sources["trial-decisions.zst"]]
    small = pins["files"][virtual["patch"]]["bytes"]
    scores = ["mac-short","mac-walk","ubuntu-short","ubuntu-walk"]
    out.parent.mkdir(parents=True, exist_ok=True)
    command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
               "-r","12","-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19","-pix_fmt","yuv420p",
               "-movflags","+faststart",str(out)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        def hold(im,ticks):
            data=im.tobytes()
            for _ in range(ticks):
                encoder.stdin.write(data)
        def camera(role,number,restored=False):
            path=recovered if restored else original_pair/role/"decisions.zst"
            return frame_at(path,rows[role],number)[1]
        def show(im,draw,slot,row,raw,label,color,arrow=None):
            pos=row["maze_tiles"].index("@")
            view=crop(raw,pos,pos,color,arrow)
            h=row["hud"]
            panel(im,draw,slot,label,color,view,f"{row['seconds']:.1f} s    ·    Floor {h['floor']}",
                  f"{h['battery']} charge    ·    {h['nutrients']} nutrients")
        for number in range(start,start+37,4):
            im,d=scene("Two players on the same board","Both recordings keep every original game picture.")
            for i,(role,label,color) in enumerate((("parent","Selected notebook",BLUE),("trial","Pickup trial",GREEN))):
                row=by_frame[role][number]
                key=row["params"].get("key") if number==start else None
                show(im,d,i,row,camera(role,number),label,color,key)
            d.text((47,673),f"Two complete 100-second camera files    {mb(local['original_camera_bytes'])}",font=font(24),fill=DIM)
            hold(im,23 if number==start else 2)
        im,d=scene("Store the first camera once","The second player's original recording can be reconstructed from the differences.")
        total=local["original_camera_bytes"]
        for i,(label,size,color) in enumerate((("Two full cameras",total,BLUE),("First camera plus differences",local["compact_camera_and_manifest_bytes"],GREEN))):
            y=195+i*150
            d.text((55,y),label,font=font(31,True),fill=WHITE)
            d.text((938,y),mb(size),font=font(38,True),fill=color)
            d.rounded_rectangle((58,y+58,58+int(1030*size/total),y+92),radius=6,fill=color)
        d.text((55,548),f"{mb(full)} first camera    +    {mb(small)} differences",font=font(36,True),fill=GREEN)
        d.text((55,628),"The game receipts travel with either version.",font=font(26),fill=DIM)
        hold(im,42)
        for number in range(start+36,end+1,4):
            row=by_frame["trial"][number]
            a=camera("trial",number);b=camera("trial",number,True)
            if a!=b:raise ValueError(f"Different JPEG at frame {number}")
            im,d=scene("Play the restored recording","Both panels show the same original JPEG from the pickup trial.")
            show(im,d,0,row,a,"Full download",BLUE)
            show(im,d,1,row,b,"Restored from differences",GREEN)
            d.text((47,673),f"Original and restored picture    {row['image_sha256'][:16]}    ·    {row['seconds']:.1f} seconds",font=font(23),fill=DIM)
            hold(im,25 if number==end else 2)
        im,d=scene("Four complete comparisons","Each restored trial matched its original file, every decision and the pictured score.")
        for x,word in ((55,"Camera pair"),(580,"Original"),(858,"Compact")):
            d.text((x,180),word,font=font(31,True),fill=DIM)
        labels=("Mac · 100 s","Mac · 200 s","Ubuntu · Nov 20 · 240 s","Ubuntu · Nov 19 · 240 s")
        for i,(case,label) in enumerate(zip(scores,labels)):
            entry=results["cases"][case];y=248+70*i
            for x,word,color in ((55,label,WHITE),(580,mb(entry["original_camera_bytes"]),BLUE),(858,mb(entry["compact_camera_and_manifest_bytes"]),GREEN)):
                d.text((x,y),word,font=font(34,True),fill=color)
        d.text((55,583),f"{results['matched_decisions']:,} recorded decisions reproduced",font=font(37,True),fill=GREEN)
        d.text((55,657),"Camera and manifest sizes  ·  Decimal MB  ·  Identical practice records excluded",font=font(23),fill=DIM)
        hold(im,55)
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Camera comparison encoding failed")


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("original_mac","restored_mac","results","output"):cli.add_argument(key,type=Path)
    args=cli.parse_args()
    render(args.original_mac,args.restored_mac,json.loads(args.results.read_bytes()),args.output)
