"""Cut the two Ubuntu finishes from the original game cameras and clocks."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from PIL import Image,ImageDraw
COLOR=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(COLOR))
from film import Camera,DIM,font,INK,PAPER,panel


def render(root,report,destination):
    clocks=json.loads(report.read_bytes())
    destination.parent.mkdir(parents=True,exist_ok=True)
    total=0
    edits=[]
    with subprocess.Popen(["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","10","-i","-",
                           "-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","18","-pix_fmt","yuv420p",
                           "-movflags","+faststart",str(destination)],stdin=subprocess.PIPE) as encoder:
        for case,viewport in (("oblong","896 × 660"),("compact","816 × 636")):
            roles=("selected","revised")
            cameras=[Camera(root/(r+"-"+case)) for r in roles]
            cases=[clocks[r+"-"+case] for r in roles]
            assert cameras[0].seed==cameras[1].seed and [c["win"] for c in cases]==[False,True]
            win_frame=round(cases[1]["win_visible_s"]*20)
            for frame in range(win_frame-60,win_frame+50,2):
                page=Image.new("RGB",(1280,720),PAPER)
                draw=ImageDraw.Draw(page)
                draw.text((38,14),"Two unopened boards",font=font(43,True),fill=INK)
                draw.text((39,79),"Color Hunter   /   Ubuntu   /   "+viewport,font=font(22),fill=DIM)
                draw.text((1035,77),f"Game {frame/20:.1f} s",font=font(23,True),fill=INK)
                for i,cam in enumerate(cameras):
                    x=36+612*i
                    panel(page,x,cam,frame,("Previous notebook","Faint-color reader")[i])
                    if frame>=win_frame:
                        caption=("Board still visible","Game displays “You win!!!”")[i]
                        draw.text((x+14,651),caption,font=font(24,True),fill=INK)
                encoder.stdin.write(page.tobytes());total+=1
            edits.append({"case":case,"seed":cameras[0].seed,"first_frame":win_frame-60,"last_frame":win_frame+48,
                          "win_frame":win_frame,"end_images":[c["final_image"] for c in cases]})
        encoder.stdin.close()
        if encoder.wait():raise RuntimeError("Encoding failed")
    return {"sha256":sha256(destination.read_bytes()).hexdigest(),"bytes":destination.stat().st_size,"fps":10,
            "frames":total,"seconds":total/10,"host":"Ubuntu","edits":edits}


if __name__=="__main__":
    print(json.dumps(render(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
