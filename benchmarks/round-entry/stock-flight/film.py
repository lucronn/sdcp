"""Show two witnessed reserve losses and the first live waypoint change at a readable speed."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
from subprocess import PIPE, Popen
import sys

from PIL import Image, ImageDraw, ImageFont


FPS = 10
SIZE = (1280, 720)
BG, INK, FAINT = "#111C26", "#F6F5EC", "#ACBCC4"
LEFT, RIGHT = "#F9BA82", "#8AE5CB"
PANEL = (586, 366)


def read(path):
    return json.loads(path.read_bytes())


def pin(path):
    return sha256(path.read_bytes()).hexdigest()


def checked(value, message):
    if not value:
        raise ValueError(message)


def keys(row):
    if row["tool"] != "sequence":
        return row["tool"].capitalize()
    choices = {tuple(step.get("keys", [])) for step in row["params"]["steps"]}
    checked(len(choices)==1, "Multiple steering commands at the selected instant")
    ks = choices.pop()
    names = {"w":"Up","s":"Down","a":"Left","d":"Right"}
    return " + ".join(names[k] for k in ks) or "No direction"


def ledger(run, grade):
    data = (run/"turns.jsonl").read_bytes()
    checked(sha256(data).hexdigest()==grade["files"]["turns.jsonl"],"Camera ledger differs from its score")
    return {r["frame"]:r for r in map(json.loads,data.splitlines())}


@lru_cache(maxsize=100)
def pictured(folder, digest):
    raw = (folder/"decision-pictures"/(digest+".jpg")).read_bytes()
    checked(sha256(raw).hexdigest()==digest,"Changed video source")
    with Image.open(BytesIO(raw)) as picture:
        checked(picture.size==(1600,1000),"Wrong arcade camera")
        return picture.convert("RGB").resize(PANEL,Image.Resampling.LANCZOS)


def render(args):
    bg = args.benchmarks.parent/"site/fonts"
    @lru_cache(maxsize=24)
    def face(size, bold):
        return ImageFont.truetype(str(bg/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)

    stock, fresh = [read(args.grades/(name+".json")) for name in ("stock","fresh")]
    checked(stock["status"]==fresh["status"]=="verified","Both ten-minute comparisons must be verified")
    dirs=[args.runs/arm for arm in ("stock-r35","stock-r36")]
    rows=[ledger(d,stock[arm]) for d,arm in zip(dirs,("parent","trial"),strict=True)]
    branch=stock["comparison"]["first_changed_control"]
    checked(branch and branch["shared_camera_direction_change_with_following_receipts"],"No grounded first branch")
    first=branch["frame"]
    decisions=[keys(x[first]) for x in rows]
    checked(decisions[0]!=decisions[1],"Directions agree at the recorded change")
    events={r["frame"]:r for r in read(args.grades/"stock-r36.json")["reserve_drops"]}
    trace = read(args.grades/"patrol-stock-r36.json")
    checked(trace["recorded_arm"]=="candidate" and trace["ledger_sha256"]==stock["trial"]["files"]["turns.jsonl"]
            and trace["recorded_steering_matches"]==2999,"Different navigation replay")
    switch = next(event for event in trace["switches"] if event["frame"]==first)
    checked(switch["jpeg"]==rows[1][first]["image_sha256"] and switch["new_keys"]==switch["keys_recorded"],
            "Different first patrol change")
    markers = {first:switch["position"]}
    for event in switch["losses"]:
        checked(event["accepted"] and all(rows[1][r["frame"]]["image_sha256"]==r["sha256"]
                for r in event["pictures"]),"Different recorded loss")
        markers[event["source_frame"]]=event["position"]
    previous=tuple(e["first_lower_frame"] for e in switch["losses"])
    checked(len(set(previous))==2 and sorted(previous)==list(previous) and all(f in events and f<first for f in previous),
            "Expected both earlier confirmed losses from the trial's patrol report")
    timeline=[]
    def scene(frame, count, heading, detail, status):
        timeline.append(dict(frame=frame, frames=count, heading=heading, detail=detail, status=status))
    scene(previous[0]-8,51,"Can the pilot learn from losing two ships?",
          "Two notebooks play the same arcade course. Both start on the same four-waypoint patrol.","PAUSED")
    for i,f in enumerate(previous,1):
        drop=events[f]
        heading=f"First loss on this route" if i==1 else "A second ship is lost near the same spot"
        detail=f"The reserve counter falls from {drop['before']} to {drop['after']}. Both notebooks still steer the same way."
        for t in range(f-20,f+13,4):
            scene(t,3,heading,detail,"SLOW REPLAY")
        scene(f+4,35,heading,detail,"PAUSED")
    scene(first,69,"The next time through, the pilots disagree.",
          f"Both see this exact picture. The previous pilot asks for {decisions[0].lower()}. The trial asks for {decisions[1].lower()}.","PAUSED")
    for t in range(first+4,first+61,4):
        scene(t,4,"The game kept both commands.",
              "The cameras now show what happened after the two routes split.","HALF SPEED")
    following = {}
    for role in ("r35","r36"):
        drops=read(args.grades/("stock-"+role+".json"))["reserve_drops"]
        following[role]=next((drop["frame"] for drop in drops if drop["frame"]>first),None)
    if all(following.values()):
        a,b=following["r35"],following["r36"]
        first_loss=min(a,b)
        for t in range(first_loss-12,first_loss+5,4):
            scene(t,3,"Where did the next ship go?",
                  "Watch the reserve counters after the pilots take different routes.","SLOW REPLAY")
        scene(max(a,b)+4,67,"Time from the turn to the next reserve loss",
              f"Revision 35 kept its next ship for {(a-first)/20:.1f} seconds. Revision 36 kept it for {(b-first)/20:.1f} seconds.","PAUSED")
    scene(11996,84,"Best cash balance in a single game",
          "Each course ran for ten minutes. These are confirmed balances from the public practice game.","FINAL PICTURE")

    sources = [set(),set()]
    def paint(s):
        canvas=Image.new("RGB",SIZE,BG)
        draw=ImageDraw.Draw(canvas)
        def label(x,y,words,size,color=INK,bold=False,limit=1200):
            f=face(size,bold)
            checked(f.getlength(words)<=limit and y+size<720,words)
            draw.text((x,y),words,font=f,fill=color,anchor="lt")
        frame=s["frame"]
        final=frame==11996
        label(36,30,"Asteroid Capitalist",34,INK,True,850)
        label(976,40,s["status"],21,FAINT,True,280)
        label(36,88,s["heading"],35,INK,True)
        label(37,140,s["detail"],23,FAINT)
        for i,(x,who,col) in enumerate(((36,"Revision 35",LEFT),(658,"Revision 36",RIGHT))):
            row=rows[i][frame]
            jpeg=row["image_sha256"]
            sources[i].add(jpeg)
            label(x,192,who,27,col,True,310)
            label(x+357,196,f"Game time {frame/20:.1f} s",20,FAINT,False,230)
            canvas.paste(pictured(dirs[i],jpeg),(x,239))
            if frame in markers:
                px,py=markers[frame]
                cx,cy=x+round((px+.5)*PANEL[0]/200),239+round((py+.5)*PANEL[1]/125)
                draw.ellipse((cx-12,cy-12,cx+12,cy+12),outline=col,width=3)
            if final:
                role=("parent","trial")[i]
                a,b=stock[role]["best_single_cash"],fresh[role]["best_single_cash"]
                label(x,635,f"Stock   ${a:,}     Fresh   ${b:,}",29,col,True,586)
            else:
                label(x,628,"Movement",19,FAINT,False,190)
                label(x,657,keys(row),32,col,True,586)
                if type(row.get("ships")) is int:
                    label(x+341,652,f"{row['ships']} reserves",24,INK,False,245)
        return canvas

    args.output.parent.mkdir(parents=True,exist_ok=True)
    checked(not args.output.exists(),"Use a new video output")
    cmd=["ffmpeg","-v","error","-nostdin","-n","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
         "-r",str(FPS),"-i","pipe:0","-an","-c:v","libx264","-threads","2","-preset","veryfast",
         "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(args.output)]
    with Popen(cmd,stdin=PIPE) as process:
        try:
            for s in timeline:
                pixels=paint(s).tobytes()
                for _ in range(s["frames"]):
                    process.stdin.write(pixels)
        finally:
            process.stdin.close()
        checked(process.wait()==0,"Video encoder failed")
    return dict(fps=FPS,video_frames=sum(s["frames"] for s in timeline),stock_change=first,loss_frames=previous,
                stock=pin(args.grades/"stock.json"),fresh=pin(args.grades/"fresh.json"),
                next_reserve_loss_frames=following,source_frames=[sorted(keys) for keys in sources],scenes=timeline,video=pin(args.output))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for field in ("benchmarks","grades","runs","output"):
        cli.add_argument(field,type=Path)

    print(json.dumps(render(cli.parse_args()),indent=2))
