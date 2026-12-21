"""Make the published board comparison from the original JPEG and the two recorded Linux reads."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image, ImageDraw, ImageFont


def render(study, repo):
    result=json.loads((study/"hosted-board-profile.json").read_bytes())["profiles"]
    with tarfile.open(study/"original-boards.tar.gz") as bundle:
        record,=[r for r in json.load(bundle.extractfile("boards.json")) if
                 r["host"]=="VPS" and r["seed"]==834109 and r["position"]=="initial"]
        data=bundle.extractfile(record["jpeg"]+".jpg").read()
    assert sha256(data).hexdigest()==record["jpeg"]
    old,new=[next(r for r in result[role+"-minimal"]["rows"] if r["jpeg"]==record["jpeg"])
             for role in ("parent","candidate")]
    assert old["read"] is None and new["read"]==record["board"] and record["reserved"]
    fonts=repo/"site/fonts"
    def font(name,size):
        return ImageFont.truetype(str(fonts/name),size)
    title=font("barlow-semibold.ttf",34); label=font("dm-sans-bold.ttf",20)
    regular=font("dm-sans.ttf",18);digits=font("barlow-semibold.ttf",27)
    canvas=Image.new("RGB",(890,465),"#f7f5ef");draw=ImageDraw.Draw(canvas)
    draw.text((24,16),"Reading a board without system fonts",font=title,fill="#182c31")
    draw.text((24,70),"Original game picture",font=label,fill="#23393f")
    img=Image.open(BytesIO(data)).convert("RGB")
    center=img.width//2
    crop=img.crop((center-122,185,center+122,429)).resize((306,306),Image.Resampling.LANCZOS)
    canvas.paste(crop,(24,104))
    draw.text((24,426),"Reserved Linux picture · 4 × 4 puzzle",font=regular,fill="#455a60")
    draw.text((378,70),"Previous notebook",font=label,fill="#263b40")
    draw.text((378,107),"No complete board",font=regular,fill="#6f4b40")
    draw.text((378,166),"Portable digits",font=label,fill="#263b40")
    for i,value in enumerate(new["read"]):
        x=378+52*(i%4);y=201+51*(i//4)
        draw.rectangle((x,y,x+46,y+45),fill="#e1ece6" if value else "#f1f1e8")
        if value:
            draw.text((x+23,y+22),str(value),font=digits,anchor="mm",fill="#164a3d")
    score_x=618
    draw.text((score_x,70),"All 32 pictures",font=label,fill="#263b40")
    draw.text((score_x,112),f"Previous     {result['parent-minimal']['exact']} / 32",font=regular,fill="#6f4b40")
    draw.text((score_x,146),f"Candidate   {result['candidate-minimal']['exact']} / 32",font=regular,fill="#164a3d")
    draw.text((378,426),"Both read all 32 with system fonts.",font=regular,fill="#455a60")
    canvas.save(study/"linux-board.png")


if __name__=="__main__":
    render(Path(sys.argv[1]).resolve(),Path(sys.argv[2]).resolve())
