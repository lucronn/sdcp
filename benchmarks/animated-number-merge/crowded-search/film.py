"""Make the two side-by-side replays from delivered organizer JPEGs."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont

HERE=Path(__file__).resolve().parent
FONTS=HERE.parents[2]/"site/fonts"
PAPER,INK,MUTED="#f7f4ec","#152b24","#50645b"
LABELS=("Current player","Deeper search")


def text(draw,xy,value,size,bold=False,color=INK):
    font=ImageFont.truetype(str(FONTS/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)
    draw.text(xy,value,font=font,fill=color)


def shot(panel, target):
    timeline = panel
    row,path=min(timeline,key=lambda item:abs(item[0]["seconds"]-target))
    blob=path.read_bytes()
    assert sha256(blob).hexdigest()==row["picture"]
    return Image.open(BytesIO(blob)).convert("RGB"),row


def panel(folder):
    rows=json.loads((folder/"timeline.json").read_bytes())
    by_frame={r["frame"]:r for r in rows}
    samples=[(by_frame[int(p.stem)],p) for p in (folder/"frames").glob("*.jpg")]
    return samples


def display(course, sides, seconds):
    page=Image.new("RGB",(1120,660),PAPER)
    d=ImageDraw.Draw(page)
    text(d,(32,18),"2048 from a crowded board",39,True)
    text(d,(32,72),f"Saved game {course.upper()}   ·   Same opening, same seed, 90 seconds to play",22,color=MUTED)
    refs=[]
    for x,label,side in zip((42,592),LABELS,sides,strict=True):
        im,row=shot(side,seconds)
        text(d,(x,120),label,27,True)
        box=im.crop((167,270,673,777)).resize((430,430),Image.Resampling.LANCZOS)
        page.paste(box,(x,171))
        # Use the actual printed counters, including any points still animating.
        score=im.crop((405,83,675,148)).resize((175,42),Image.Resampling.LANCZOS)
        page.paste(score,(x+255,115))
        text(d,(x,612),f"Game clock  {row['seconds']:.1f} s",21,color=MUTED)
        refs.append(dict(frame=row["frame"],picture=row["picture"],seconds=row["seconds"]))
    return page, refs


def decision(live, record):
    a, b = record["previous"], record["trial"]
    assert record["reproduced"] and a["picture"] == b["picture"]
    with tarfile.open(live / "crowded-a-previous/original-game.tar.gz") as archive:
        raw = archive.extractfile("pictures/" + a["picture"] + ".jpg").read()
    assert sha256(raw).hexdigest() == a["picture"]
    page = Image.new("RGB", (1120, 660), PAPER)
    d = ImageDraw.Draw(page)
    text(d, (32, 20), "The first 34 moves were identical.", 42, True)
    text(d, (32, 82), f"At {a['seconds']:.1f} seconds both players received this exact picture.", 27, color=MUTED)
    board = Image.open(BytesIO(raw)).crop((167, 270, 673, 777))
    page.paste(board.resize((444, 444), Image.Resampling.LANCZOS), (34, 152))
    old, new, partial = record["search"]
    assert old["complete"] and new["complete"] and not partial["complete"]
    text(d, (520, 165), "With two empty squares left", 31, True)
    text(d, (520, 241), f"Looking {old['depth']} moves ahead", 25, color=MUTED)
    text(d, (520, 278), old["arrow"].removeprefix("Arrow").upper(), 45, True)
    text(d, (520, 363), f"Looking {new['depth']} moves ahead", 25, color=MUTED)
    text(d, (520, 400), new["arrow"].removeprefix("Arrow").upper(), 45, True, "#16634c")
    text(d, (520, 494), "Looking six ahead exceeded the", 24)
    text(d, (520, 529), "search budget. SDCP kept the last", 24)
    text(d, (520, 564), "choice it had finished checking.", 24)
    return page


def live_results():
    games = json.loads((HERE / "games.json").read_bytes())
    page = Image.new("RGB", (1120, 660), PAPER)
    d = ImageDraw.Draw(page)
    text(d, (34, 35), "What happened in the browser?", 42, True)
    text(d, (34, 103), "Final pictured scores after 90 seconds", 25, color=MUTED)
    text(d, (504, 197), LABELS[0], 27, True)
    text(d, (797, 197), LABELS[1], 27, True)
    for y, course in ((276, "a"), (380, "b")):
        text(d, (34, y), "Saved game " + course.upper(), 29, True)
        for x, role in ((504, "previous"), (797, "trial")):
            score = games[course + "-" + role]["reviewed_score"]
            text(d, (x, y - 9), f"{score:,}", 45, True)
    text(d, (34, 528), "Both won game B. The deeper search finished 40 points behind in game A.", 26)
    text(d, (34, 581), "The wider test on the next screen used the same game rules.", 22, color=MUTED)
    return page


def summary(panel_scores, full_scores):
    page=Image.new("RGB",(1120,660),PAPER)
    d=ImageDraw.Draw(page)
    text(d,(34,27),"Did it recover more games?",42,True)
    text(d,(34,91),"Each pair started on the same board and used the same tile generator.",24,color=MUTED)
    text(d,(665,171),"Current",24,True)
    text(d,(864,171),"Revised",24,True)
    a,b=panel_scores["archived"]["before"],panel_scores["archived"]["after"]
    for y,label,left,right in ((244,"Survived a crowded continuation",f"{a['survived']}/96",f"{b['survived']}/96"),
                               (340,"Reached 2048 within 64 moves",f"{a['wins']}/96",f"{b['wins']}/96"),
                               (448,"Won from a normal two-tile opening",f"{full_scores[0]['wins']}/16",f"{full_scores[1]['wins']}/16")):
        text(d,(34,y),label,27,True)
        text(d,(663,y-8),left,38,True)
        text(d,(863,y-8),right,38,True,"#16634c")
    text(d,(34,584),"Counts are from rule simulations. The two replays used the original browser game.",21,color=MUTED)
    return page


def render(live, panels, full, movie, receipt):
    references={}
    lines=[]
    movie.parent.mkdir(parents=True,exist_ok=True)
    with TemporaryDirectory() as work:
        scratch=Path(work)
        def add(im, duration):
            idx=len(lines)//2
            name=f"{idx}.png"
            im.save(scratch/name)
            lines.extend((f"file '{name}'",f"duration {duration}"))
        divergence = json.loads((HERE / "first-different.json").read_bytes())["a"]
        add(decision(live, divergence), 5)
        references["decision"] = divergence["previous"]["picture"]
        for course in ("a","b"):
            sides=[panel(live/f"crowded-{course}-{role}") for role in ("previous","trial")]
            references[course]=[]
            for second in (0,*range(2,90,2),90):
                page,sources=display(course,sides,second)
                add(page,1.2 if second in (0,90) else .12)
                references[course].append(sources)
        add(live_results(), 4)
        scores=json.loads(panels.read_bytes())
        whole=[json.loads((full/(r+".json")).read_bytes()) for r in ("previous","trial")]
        add(summary(scores,whole),4)
        lines.append(lines[-2])
        (scratch/"frames.txt").write_text("\n".join(lines)+"\n")
        subprocess.run(["ffmpeg","-y","-loglevel","error","-f","concat","-safe","0","-i","frames.txt",
                        "-vf","fps=25,format=yuv420p","-c:v","libx264","-crf","19","-threads","2",
                        "-movflags","+faststart",str(movie)],cwd=scratch,check=True)
    receipt.write_text(json.dumps(dict(sha256=sha256(movie.read_bytes()).hexdigest(),sources=references),indent=2)+"\n")


if __name__=="__main__":
    render(*(Path(arg).resolve() for arg in sys.argv[1:]))
