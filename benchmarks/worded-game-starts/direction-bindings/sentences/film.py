"""Draw the paired controls and results on the original organizer pictures."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[3] / "site/fonts"
PAPER, INK, MUTED, GREEN = "#f6f3eb", "#182c25", "#53665c", "#136447"
SIZE = (1120, 650)


def label(d, xy, value, size, bold=False, color=INK):
    font = ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)
    d.text(xy, value, font=font, fill=color)


class Footage:
    def __init__(self, folder):
        self.timeline = json.loads((folder/"timeline.json").read_bytes())
        self.result = json.loads((folder/"result.json").read_bytes())
        self.pictures = {}
        keys = {r["picture"] for r in self.timeline}
        with tarfile.open(folder/"game.tar.gz") as bundle:
            for member in bundle:
                key = Path(member.name).stem
                if member.name.startswith("pictures/") and key in keys:
                    data = bundle.extractfile(member).read()
                    assert sha256(data).hexdigest() == key
                    self.pictures[key] = data
        assert self.pictures.keys() == keys

    def frame(self, seconds):
        index = min(range(len(self.timeline)), key=lambda i:abs(self.timeline[i]["seconds"]-seconds))
        row = self.timeline[index]
        last = next((v for v in reversed(self.timeline[:index+1]) if v["key"]), None)
        image = Image.open(BytesIO(self.pictures[row["picture"]])).convert("RGB")
        return image, row, last


def board_pair(left, right, seconds, intro):
    page = Image.new("RGB",SIZE,PAPER)
    d = ImageDraw.Draw(page)
    label(d,(32,12),"Which key moves the blue player right?" if intro else "Same puzzle. Reversed controls.",38,True)
    label(d,(32,67),"The same notebook reads two sets of controls." if intro else "Push the yellow crates onto the pink circles. Each game runs on its own clock.",22,color=MUTED)
    sources = []
    for i, (source, x) in enumerate(((left,38),(right,600))):
        image, row, last = source.frame(seconds)
        if row["board"] == {"won": True}:
            view = image.crop((95,42,865,765))
        else:
            view = image.crop((251,57,861,744))
        view.thumbnail((427,430),Image.Resampling.LANCZOS)
        page.paste(view,(x,155))
        label(d,(x,115),("Original keys","Reversed keys")[i],25,True)
        line = "First key" if intro else "Last key pressed"
        label(d,(x,596),line,20,color=MUTED)
        label(d,(x + (100 if intro else 182),585),last["key"].upper() if last else "—",35,True,GREEN)
        label(d,(x+272,597),f'{row["seconds"]:.1f} s',20,color=MUTED)
        sources.append(dict(frame=row["frame"],picture=row["picture"],key=(last["key"] if last else None),
                            key_frame=(last["frame"] if last else None)))
    return page, sources


def tiles(before, after):
    page = Image.new("RGB",SIZE,PAPER)
    d = ImageDraw.Draw(page)
    label(d,(32,12),"The same reader in a different game",38,True)
    label(d,(32,72),"2048 listed H, J, K and L. The board, seed and clock matched.",24,color=MUTED)
    refs = []
    for source,x,title in ((before,38,"Previous download"),(after,600,"Sentence reader")):
        image,row,_ = source.frame(30)
        view = image.crop((167,270,673,777)).resize((383,383),Image.Resampling.LANCZOS)
        page.paste(view,(x,170))
        label(d,(x,118),title,26,True)
        moves = source.result["moves"]["move_outcomes"].get("verified",0)
        label(d,(x,568),f"{moves} verified slides",26,True)
        points = source.result["highest_agreeing_counters"][1]
        label(d,(x,606),f"{points} points confirmed on screen",19,color=MUTED)
        refs.append(dict(frame=row["frame"],picture=row["picture"],verified_slides=moves))
    return page, refs


def render(root, movie, receipt):
    src = {name:Footage(root/name) for name in ("walk-trial","reverse-trial","numbers-previous","numbers-trial")}
    left,right = src["walk-trial"],src["reverse-trial"]
    assert left.result["opening"]==right.result["opening"] and left.result["seed"]==right.result["seed"]
    same = json.loads((HERE/"same-picture.json").read_bytes())
    report = {"sokoban":[]}
    movie.parent.mkdir(exist_ok=True,parents=True)
    with TemporaryDirectory() as folder:
        scratch=Path(folder)
        index=[]
        def add(image,duration):
            name=f"{len(index)//2}.png"
            image.save(scratch/name)
            index.extend([f"file '{name}'",f"duration {duration}"])
        for second in [0.2]+[n/5 for n in range(2,56)]:
            page, sources = board_pair(left,right,second,second==0.2)
            add(page,3.7 if second==0.2 else .16)
            report["sokoban"].append(sources)
        card,report["tiles"] = tiles(src["numbers-previous"],src["numbers-trial"])
        add(card,4.1)
        page=Image.new("RGB",SIZE,PAPER)
        d=ImageDraw.Draw(page)
        label(d,(34,38),"How often did it choose the right key?",40,True)
        label(d,(34,111),"One identical Sokoban picture. Only the wording and key assignments changed.",24,color=MUTED)
        for y,name,text in ((219,"Previous download","previous"),(317,"First revision","legend"),(415,"Sentence reader","sentences")):
            label(d,(34,y),name,29,True)
            a = same[text]
            positive = [v for k,v in a.items() if not k.startswith("invalid")]
            label(d,(590,y-9),f"{sum(v['matched'] for v in positive)} / {sum(v['total'] for v in positive)}",43,True,GREEN)
        label(d,(34,550),"The sentence reader also waited on all eight ambiguous or unrelated instructions.",22,color=MUTED)
        add(page,4.8)
        index.append(index[-2])
        (scratch/"frames.txt").write_text("\n".join(index)+"\n")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","frames.txt",
                        "-vf","fps=25,format=yuv420p","-c:v","libx264","-crf","18","-threads","2",
                        "-movflags","+faststart",str(movie.resolve())],cwd=scratch,check=True)
    report["sha256"] = sha256(movie.read_bytes()).hexdigest()
    receipt.write_text(json.dumps(report,indent=2)+"\n")


if __name__=="__main__":
    render(*(Path(arg) for arg in sys.argv[1:]))
