"""Show a real three-tile move and the two complete routes on the same fresh board."""
from bisect import bisect_right
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys
from PIL import Image,ImageDraw

HERE=Path(__file__).resolve().parent
base=run_path(str(HERE.parent/"arrow-direction/film.py"))
font,board=base["font"],base["board"]
PAPER,INK,DIM,GREEN=base["PAPER"],base["INK"],base["DIM"],base["GREEN"]
W,H,FPS=1080,660,20


def read(path):
    return json.loads(path.read_bytes())


def movie(live,analysis,repeat_report,route_report,out,receipt):
    summary=read(repeat_report)["games"]
    cuts=read(route_report)["fresh-four"]["search_changes"]
    sources=[]
    for role in ("previous","trial"):
        case="fresh-four-"+role
        game=live/case/"game"
        pictures={round(t*20):game/"pictures"/(key+".jpg") for p in read(game/"pictures.json") for t,key in p["recent"]}
        moves=read(analysis/(case+".json"))
        sources.append((pictures,moves,summary[role]))

    example=next(e for e in sources[1][1] if e["tiles"]==3)
    side=4
    start=example["from_board"].index(0)
    end=example["clicked"]
    step=(start-end)//example["tiles"]
    direction={1:"right",-1:"left",side:"down",-side:"up"}[step]
    axis="row" if abs(step)==1 else "column"
    label=example["from_board"][end]
    t1,t2=example["click_frame"],example["board_frame"]
    title,head,body,small=font(43,True),font(30,True),font(25),font(22)
    xs=(80,610)
    y=207
    def canvas(title_text,subtitle):
        im=Image.new("RGB",(W,H),PAPER)
        d=ImageDraw.Draw(im)
        d.text((42,24),title_text,font=title,fill=INK)
        d.text((44,85),subtitle,font=body,fill=DIM)
        d.line((43,131,1037,131),fill="#bac8bf",width=2)
        return im,d

    def outline(d,x,cell):
        row,col=divmod(cell,4)
        scale=318/202
        left=x+int((5+col*48)*scale)
        top=y+int((5+row*48)*scale)
        d.rectangle((left+2,top+2,left+int(48*scale)-3,top+int(48*scale)-3),outline=GREEN,width=4)

    out.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{W}x{H}","-r",str(FPS),
         "-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    frames=0
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as encoder:
        im,d=canvas("Three tiles moved in one click",f"The notebook clicked {label}. The tiles in its {axis} slid {direction}.")
        for x,t,heading,marked,bottom in zip(xs,(t1,t2),("Before the click","After the click"),(end,end),
                                            (f"Clicked tile   {label}","Empty square after the slide"),strict=True):
            d.text((x,156),heading,font=head,fill=INK)
            im.paste(board(sources[1][0][t],4),(x,y))
            outline(d,x,marked)
            d.text((x,548),bottom,font=body,fill=GREEN)
            d.text((x,586),f"Game clock   {t/20:.2f} s",font=small,fill=DIM)
        for _ in range(64):
            encoder.stdin.write(im.tobytes())
            frames+=1

        first=max(min(pics) for pics,_,_ in sources)
        last=min(min(max(pics) for pics,_,_ in sources),round(max(r["won_s"] for _,_,r in sources)*20)+4)
        timeline=[first]*16+list(range(first,last+1,2))+[last]*36
        for tick in timeline:
            subtitle="Both notebooks received the same shuffle and the same 80-second clock."
            if cuts:
                cut=max(cuts,key=lambda c:c["previous"]-c["chosen"])
                index=cut["after_confirmed_clicks"]
                if index and tick>=sources[1][1][index-1]["board_frame"]:
                    subtitle=f'After click {index}, the planner cut the remaining route from {cut["previous"]} clicks to {cut["chosen"]}.'
            im,d=canvas("Two routes through the same puzzle",subtitle)
            for x,(pics,moves,data),heading in zip(xs,sources,("One tile per click","Whole-line planner"),strict=True):
                d.text((x,156),heading,font=head,fill=INK)
                t=max(f for f in pics if f<=tick)
                im.paste(board(pics[t],4),(x,y))
                count=bisect_right([m["board_frame"] for m in moves],tick)
                d.text((x,542),f"{count} confirmed clicks",font=body,fill=DIM)
                win=data["won_s"]
                text=(f"Solved at {win:.1f} s" if win is not None and tick>=round(win*20)
                      else "Time expired" if tick==last else "Playing")
                d.text((x,581),text,font=head,fill=GREEN if text.startswith("Solved") else INK)
            d.text((43,629),f"Organizer camera    ·    Game clock  {tick/20:.2f} s    ·    Playback  2×",font=small,fill=DIM)
            encoder.stdin.write(im.tobytes())
            frames+=1
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("ffmpeg failed")
    receipt.write_text(json.dumps(dict(sha256=sha256(out.read_bytes()).hexdigest(),width=W,height=H,fps=FPS,
                                       frames=frames,demonstrated_click=example),indent=2)+"\n")


if __name__=="__main__":
    movie(*(Path(s).resolve() for s in sys.argv[1:]))
