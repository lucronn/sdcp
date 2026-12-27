"""Show the two actual games around the first different refill decision."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw
from race import BENCH,HERE

sys.path.insert(0,str(BENCH/"odd-color-tiles"))
from film import Camera,DIM,INK,LINE,PAPER,font


def render(selected,trial,report,source,output):
    sys.path.insert(0,str(source))
    from agent import track_image
    outcome=json.loads(report.read_bytes())
    witness=json.loads((HERE/"archived-decision.json").read_bytes())
    assert outcome["first_action"]==356 and outcome["first_picture"]>356 and outcome["same_picture_at_356"]
    assert outcome["actions_at_356"]=={"selected":witness["first_difference"]["recorded"],"trial":witness["first_difference"]["replay"]}
    cams={"selected":Camera(selected),"trial":Camera(trial)}
    assert cams["selected"].seed==cams["trial"].seed
    frames=[*(("approach",f) for f in range(328,356,2)),*(("decision",356) for _ in range(25)),
            *(("pickup",f) for f in range(357,361) for _ in range(3)),*(("return",f) for f in range(361,385) for _ in range(2)),
            *(("finish",596) for _ in range(20))]
    output.parent.mkdir(parents=True,exist_ok=True)
    args=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10","-i","-",
          "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    captions={"approach":"Both drivers saw the same road and had the same keys in flight.",
              "decision":"The next two keys were already scheduled. They would reach the blue refill.",
              "pickup":"At 17.90 s the pictured health rose. The new command could only start after that.",
              "return":"The stripe turns green when the car gets back on it.",
              "finish":"Final scores from the game camera."}
    names={"selected":"Released notebook","trial":"Queued-refill trial"}
    with subprocess.Popen(args,stdin=subprocess.PIPE) as encoder:
        for phase,frame in frames:
            page=Image.new("RGB",(1280,720),PAPER)
            draw=ImageDraw.Draw(page)
            draw.text((39,15),"The refill was already on the route",font=font(42,True),fill=INK)
            draw.text((41,75),"Off Line  /  Standard organizer course  /  Mac",font=font(22),fill=DIM)
            draw.text((1020,75),f"Game {frame/20:.2f} s",font=font(21,True),fill=INK)
            for idx,(role,cam) in enumerate(cams.items()):
                x=37+609*idx
                draw.rounded_rectangle((x,119,x+591,630),radius=14,fill="white",outline=LINE)
                draw.text((x+18,134),names[role],font=font(25,True),fill=INK)
                key=cam.frames[frame]
                data=(cam.folder/"pictures"/(key+".jpg")).read_bytes()
                assert sha256(data).hexdigest()==key
                img=track_image(data)
                assert img.size==(256,256)
                view=img.resize((394,394),Image.Resampling.NEAREST)
                px=x+98;py=179
                page.paste(view,(px,py))
                if phase=="decision":
                    l,t,r,b=witness["confirmed_square"]["box"]
                    outer=(px+int(l*394/256)-4,py+int(t*394/256)-4,px+int(r*394/256)+4,py+int(b*394/256)+4)
                    draw.rectangle(outer,outline="#132c35",width=3)
                if phase=="decision":
                    text={"selected":"Next command: Down × 4","trial":"Next command: Left × 4"}[role]
                elif phase=="return":
                    text=f"Back on green at {outcome['return_after_356'][role]/20:.2f} s"
                elif phase=="finish":
                    text=f"{outcome[role]['score']['value']} points"
                else:
                    text=""
                if text:draw.text((x+18,585),text.replace("Next command: ","Next command  ·  "),font=font(22,True),fill=INK)
            draw.text((40,653),captions[phase],font=font(22),fill=DIM)
            encoder.stdin.write(page.tobytes())
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Video encoding failed")
    return {"sha256":sha256(output.read_bytes()).hexdigest(),"bytes":output.stat().st_size,"frames":len(frames),
            "seconds":len(frames)/10,"fps":10,"first_changed_action":356,"first_changed_picture":outcome["first_picture"],
            "finish_scores":{k:outcome[k]["score"]["value"] for k in cams},"return_frames":outcome["return_after_356"]}


if __name__=="__main__":
    print(json.dumps(render(*(Path(s).resolve() for s in sys.argv[1:])),indent=2))
