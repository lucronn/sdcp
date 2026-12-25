"""Render the two original maze cameras and the measured rematches."""
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path
import subprocess
import tarfile
from tempfile import TemporaryDirectory

from PIL import Image, ImageDraw, ImageFont
from circuits import BENCH, HERE, read

SIZE = (1120, 632)
PAPER, INK, MUTED, GREEN, RUST = "#F7F4EC", "#182822", "#43594D", "#12664F", "#934D28"
FONTS = BENCH.parent / "site/fonts"


def label(draw, xy, words, size, bold=False, fill=INK):
    face = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    draw.text(xy, words, fill=fill, font=ImageFont.truetype(str(FONTS / face), size))


def board(title, sub):
    page = Image.new("RGB", SIZE, PAPER)
    d = ImageDraw.Draw(page)
    label(d, (34, 19), title, 43, True)
    label(d, (36, 83), sub, 23, fill=MUTED)
    return page, d


def pictures(path, first):
    photos = {}
    with tarfile.open(path) as archive:
        for role, rows in first.items():
            for frame, row in rows.items():
                data = archive.extractfile(f"{role}/{frame}.jpg").read()
                assert sha256(data).hexdigest() == row["image_sha256"]
                photos[role, frame] = Image.open(BytesIO(data)).convert("RGB")
    return photos


def camera(page, xy, image):
    # Identical rectangle in both real 1,600 x 1,000 camera images.
    assert image.size == (1600, 1000)
    page.paste(image.crop((658, 460, 1308, 850)).resize((505,303), Image.Resampling.NEAREST), xy)


def comparison(photos, rows, frame, title, sub, captions, foot):
    page, d = board(title, sub)
    for x, role, heading, cap in zip((36,578),("selected","candidate"),("Default player","Menu reader"),captions, strict=True):
        label(d,(x,129),heading,27,True)
        if str(frame) in rows[role]:
            camera(page,(x,180),photos[role,str(frame)])
        else:
            d.rectangle((x,180,x+504,482),fill="#E4E8E1")
            label(d,(x+46,301),"No decision on this frame",32,True,MUTED)
        label(d,(x,495),cap,28,True)
    label(d,(36,565),foot,24,fill=MUTED)
    return page


def pages(path):
    report, results = read(HERE / "original.json"), read(HERE / "results.json")
    first = report["first_gap"]
    photos = pictures(path, first)
    assert first["selected"]["148"]["params"] == first["candidate"]["148"]["params"] == {"key":"ArrowDown"}
    assert first["selected"]["152"]["tool"] == first["candidate"]["156"]["tool"] == "skip"
    assert first["selected"]["156"]["params"] == {"key":"ArrowLeft"}
    yield comparison(photos, first, 148, "Same picture. Same move.",
                     "Original Mac maze, frame 148. Both players chose the down arrow.",
                     [f"Reply in {first[role]['148']['relay_ms']:.0f} ms" for role in ("selected","candidate")],
                     "Both sides show the same area of the actual game camera."), 4.5
    yield comparison(photos, first, 152, "Only one player got the next turn.",
                     "Frame 152 was the next scheduled decision.",
                     ("Chose to wait","No reply requested"), "The empty panel is a gap in the game’s decision record."), 4.5
    yield comparison(photos, first, 156, "Now they see different positions.",
                     "Frame 156. Look at the yellow character near the center of each panel.",
                     ("Chose the left arrow","Chose to wait"), "Final scores in this run     Default  20 points     ·     Menu reader  16 points"), 4.5
    gap = next(r for r in report["original"]["candidate"]["games"]["blarglike"]["budget"]["replies"] if r["frame"]==552)
    elapsed = gap["intervals_ns"]["elapsed_ns"]/1e6
    page,d=board("Where did the longest reply spend its time?", "Frame 552. Two scheduled turns passed before the next decision.")
    for y,(words,value,col) in zip((161,290,419),(
        ("Entire measured exchange",elapsed,INK),
        ("Elapsed outside the decision function",gap["outside_callback_ns"]/1e6,GREEN),
        ("CPU time on the decision thread",gap["thread_cpu_ns"]/1e6,RUST)),strict=True):
        label(d,(36,y),words,27,True)
        d.rectangle((37,y+50,850,y+75),fill="#DFE2D9")
        d.rectangle((37,y+50,37+int(813*value/elapsed),y+75),fill=col)
        label(d,(884,y+24),f"{value:.0f} ms",37,True,col)
    label(d,(36,558),"The clocks locate the elapsed time. Its cause is still open.",24,fill=MUTED)
    yield page,6
    page,d=board("Did the maze loss repeat?", "Fresh 30-second games on the same Mac. The two players swapped order in pair B.")
    for x,heading in ((38,"Mac maze"),(394,"Default player"),(756,"Menu reader")):
        label(d,(x,171),heading,27,True)
    for y,pair in ((239,"a"),(337,"b")):
        label(d,(38,y),"Pair "+pair.upper(),30,True)
        for x,role in ((394,"selected"),(756,"candidate")):
            v=results["runs"][pair+"-"+role]["games"]["blarglike"]
            label(d,(x,y),f"{v['score']:g} points",33,True,GREEN)
            label(d,(x,y+44),f"{v['turns']} of 149 turns",22,fill=MUTED)
    passed=sum(v==4 for k,v in results["passed_games"].items() if k.startswith("reference-to-"))
    label(d,(38,485),f"{passed} of 4 fresh circuits matched the reference across every game.",29,True)
    label(d,(38,557),"Each circuit also checked the race, cave and asteroid games.",23,fill=MUTED)
    yield page,6


def render(pictures_path, out):
    with TemporaryDirectory() as temp:
        folder = Path(temp)
        lines = []
        duration = 0
        for i,(page,seconds) in enumerate(pages(pictures_path)):
            duration += seconds
            page.save(folder / f"{i}.png")
            lines.extend([f"file '{i}.png'",f"duration {seconds}"])
        lines.append(f"file '{i}.png'")
        (folder/"frames.txt").write_text("\n".join(lines)+"\n")
        out.parent.mkdir(parents=True, exist_ok=True)
        subprocess.run(["ffmpeg","-loglevel","error","-y","-f","concat","-safe","0","-i","frames.txt",
                        "-vf","fps=20,format=yuv420p","-c:v","libx264","-threads","2","-crf","18",
                        "-t",str(duration),"-movflags","+faststart",out],cwd=folder,check=True)


if __name__ == "__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("pictures",type=Path)
    cli.add_argument("out",type=Path)
    args=cli.parse_args()
    render(args.pictures.resolve(), args.out.resolve())
