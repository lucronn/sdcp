"""Make the two real race endings and their score readouts visible at a slower pace."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess

from compare import read,ROLES

HERE=Path(__file__).resolve().parent
style=run_path(str(HERE.parent/"remember-failed-road/film.py"))
FPS=20


def render(games,report,dest,host="Mac"):
    case=report["case"]
    views={r:style["Camera"](games/(case+"-"+r)) for r in ROLES}
    score={r:report["roles"][r]["best"] for r in ROLES}
    t=report["first_different_request"]
    if t is None or report["first_different_picture"] is None:
        raise ValueError("Choose a recorded finish with a visible change")
    assert views["release"].frames[t]==views["trial"].frames[t]
    end=min(max(v.frames) for v in views.values())
    finish=read(HERE/"mac-final-hud.json")
    assert (host,case,end)==(finish["host"],finish["case"],finish["frame"])
    assert all(views[r].frames[end]==finish["roles"][r]["image"] for r in ROLES)
    def summary(role):
        steps=report["contrast"][role]["scheduled_next"]
        words=[("+".join(k).replace("Arrow","") if k else "coast") for k in steps if k is not None]
        return "  /  ".join(words)
    duration=report["seconds"]
    title1="Same road. Same picture."
    title2="How much of that road is left?"
    title3="Watch the stripe"
    titles=(title1,title2,title3,"How many points did each car earn?")
    remaining=duration-t/20
    left=round(remaining*20)-4
    captions=(f"{host} development race   ·   {duration:g}-second game clock",
              f"{remaining:.1f} seconds left. The old driver plans 26 frames ahead. Its next command can affect only {left}.",
              "Green means the car is scoring. Purple means it has left the stripe.",
              f"Both cameras reached {end/20:.2f} seconds. The automatic reader missed the last point on the right.")
    timeline=([max(1,t-42)]*20+list(range(max(1,t-42),t,2)),[t]*70,
              [tick for tick in range(t+1,end+1) for _ in range(5)],[end]*65)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1000x634","-r","20","-i","-",
         "-c:v","libx264","-threads","2","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(dest)]
    dest.parent.mkdir(parents=True,exist_ok=True)
    frames=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as out:
        for i,ticks in enumerate(timeline):
            for tick in ticks:
                if i==1:
                    lines=[summary(r) for r in ROLES]
                elif i==3:
                    lines=[f"HUD {finish['roles'][r]['visible_points']}   |   Reader {report['roles'][r]['last_confirmed_score']} at {report['roles'][r]['last_confirmed_frame']/20:.2f} s" for r in ROLES]
                else:
                    lines=["Original organizer camera"]*2
                img=style["draw_frame"](titles[i],captions[i],["Selected notebook","Clock-aware trial"],
                                        [views[r].picture(tick) for r in ROLES],[tick,tick],lines)
                out.stdin.write(img.tobytes());frames+=1
        out.stdin.close()
        if out.wait():raise RuntimeError("Encoding failed")
    return dict(host=host,case=case,frames=frames,seconds=frames/FPS,width=1000,height=634,
                first_request=t,common_picture=views["release"].frames[t],
                last_pictured=[views[r].frames[end] for r in ROLES],points=score,
                sha256=sha256(dest.read_bytes()).hexdigest())


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for key in ("games","comparison","destination","receipt"):cli.add_argument(key,type=Path)
    a=cli.parse_args()
    a.receipt.write_text(json.dumps(render(a.games,read(a.comparison),a.destination),indent=2)+"\n")
