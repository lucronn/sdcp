"""Cut the two original game cameras at the exact revision and at their finishes."""
from argparse import ArgumentParser
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json
import subprocess
from PIL import Image, ImageDraw

HERE=Path(__file__).resolve().parent
style=run_path(str(HERE.parent/"rectangular-boards/film.py"))
FONT=style["FONT"]
PAPER,INK,DIM,GREEN=(style[k] for k in ("PAPER","INK","DIM","GREEN"))
W,H,FPS=1080,660,20


def read(path):
    return json.loads(path.read_bytes())


def movie(case, live, evidence, trace, destination, *,
          labels=("Selected notebook","Revised keyboard route"),
          revision_title="A shorter finish comes into view", first_difference=None, finish_card=None):
    report=read(evidence/case/"result.json")
    routes=read(trace)["shorter_routes"]
    cut=next(iter(routes),None)
    if cut is None:
        raise ValueError("Choose a game with a verified route revision")
    cameras=[]
    for role in ("selected","trial"):
        game=live/f"{case}-{role}"/"game"
        shots={round(t*20):game/"pictures"/(key+".jpg")
               for packet in read(game/"pictures.json") for t,key in packet["recent"]}
        moves=read(evidence/case/(role+"-swaps.json"))
        cameras.append((shots,[m["frame"] for m in moves], report["runs"][role]))
    change=cut["frame"]
    if cameras[1][0][change].stem!=cut["picture"]:
        raise ValueError("Revision picture differs from verified trial")
    first,second=[round(row["won_s"]*20) for _,_,row in cameras]
    latest=min(max(c[0]) for c in cameras)
    speed=4
    events=[
        (1, min(change,latest), 2, "Both start on the same puzzle", "Each arrow moves one tile. Each move has to show up on camera first."),
        (change,change,1, revision_title,
         f"The trial checks this board again. Its route drops from {cut['old_moves']} moves to {cut['new_moves']}."),
    ]
    branches=report.get("first_difference",{}) if first_difference is None else first_difference
    resume=change+1
    if branches and branches["selected"]["image_sha256"]==branches["trial"]["image_sha256"]:
        left,right=branches["selected"],branches["trial"]
        if left["tool"]==right["tool"]=="press_key" and left["frame"]>=change:
            tick=left["frame"]
            first_key=left["params"]["key"].removeprefix("Arrow")
            second_key=right["params"]["key"].removeprefix("Arrow")
            events.append((tick,tick,1,"Same picture. Two different arrows.",
                           f"The selected player presses {first_key}. The trial presses {second_key}."))
            resume=tick+1
    events.append((resume,min(latest,max(first,second)+4),speed,"Follow the two routes",
                   "The counters below come from the actual tile swaps."))
    if finish_card:
        finish_tick = events[-1][1]
        events.append((finish_tick, finish_tick, 1, *finish_card))
    title,label,body,small=FONT(43,True),FONT(30,True),FONT(25),FONT(21)
    dest=destination
    dest.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),"-i","-",
         "-c:v","libx264","-threads","2","-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    count=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        for index,(start,end,step,headline,caption) in enumerate(events):
            timeline=list(range(start,end+1,step))
            if index==0: timeline=[start]*22+timeline
            paused=start==end
            if paused: timeline=[start]*55
            if index==len(events)-1 and not paused: timeline+=[end]*40
            for tick in timeline:
                image=Image.new("RGB",(W,H),PAPER)
                draw=ImageDraw.Draw(image)
                draw.text((44,22),headline,font=title,fill=INK)
                draw.text((44,85),caption,font=body,fill=DIM)
                draw.line((44,135,1036,135),fill="#bac8bf",width=2)
                for x,name,(shots,moves,row) in zip((273,807),labels,cameras):
                    draw.text((x,157),name,anchor="mt",font=label,fill=INK)
                    board=style["board_crop"](shots[tick],4,4)
                    image.paste(board,(x-board.width//2,350-board.height//2))
                    count_at_tick = bisect_right(moves, tick)
                    unit = "move" if count_at_tick == 1 else "moves"
                    draw.text((x,519),f"{count_at_tick} verified {unit}",anchor="mt",font=body,fill=DIM)
                    if row["won_s"] is not None and tick>=round(row["won_s"]*20):
                        draw.text((x,559),f"Solved at {row['won_s']:.1f} s",anchor="mt",font=label,fill=GREEN)
                speed_note="Paused on the verified picture" if paused else f"Playback {step}×"
                draw.text((44,620),f"Original Fifteen   ·   Shuffle {report['shuffle']}   ·   Game clock {tick/20:.2f} s   ·   {speed_note}",
                          font=small,fill=DIM)
                encoder.stdin.write(image.tobytes())
                count+=1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoding failed")
    return dict(case=case,shuffle=report["shuffle"],source="two original Mac organizer cameras",first_revision=cut,
                frames=count,seconds=count/FPS,width=W,height=H,sha256=sha256(dest.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("case")
    for name in ("live","evidence","trace","destination","receipt"):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    a=cli.parse_args()
    a.receipt.write_text(json.dumps(movie(a.case,a.live,a.evidence,a.trace,a.destination),indent=2)+"\n")
