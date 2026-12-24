"""Render the complete matched standard-viewport cameras at twice game speed."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
WIDTH, HEIGHT = 1120, 650
PAPER, INK, GREEN, RED = "#f5f3eb", "#20332e", "#006b52", "#a73c2b"


def load(folder):
    frames = {}
    for row in json.loads((folder/"pictures.json").read_bytes()):
        frames.update((round(t*20),k) for t,k in row["recent"])
    assert sorted(frames) == list(range(1,1197))
    return frames


def board_state(marks, t):
    count = best = passes = 0
    last = side = None
    for event in marks:
        if event["t"] > t:
            break
        last = event
        if event["kind"] == "pass":
            count, side = 0, None
            passes += 1
        else:
            count = count+1 if side != event["side"] else 1
            side = event["side"]
            best = max(best,count)
    return count, best, passes, last


def render(root, scores, movie, *, before=None, after=None, layout="standard"):
    fonts = HERE.parents[2]/"site/fonts"
    def font(size, heavy=False):
        return ImageFont.truetype(str(fonts/("dm-sans-bold.ttf" if heavy else "dm-sans.ttf")), size)
    title, head, text, caption = font(38,True), font(25,True), font(19), font(16)
    game = json.loads(scores.read_bytes())[layout]
    intercepts = {r["frame"]:r for r in json.loads((scores.parent/"intercepts.json").read_bytes())}
    cols = []
    wide = before is not None
    panels = (("previous", "First two-paddle player", 26, before), ("trial", "With the wall reader", 572, after)) if wide else (
              ("parent", "Previous player", 26, root/"standard-parent"), ("trial", "Two-paddle player", 572, root/"standard-trial"))
    for role, heading, x, folder in panels:
        cols.append((heading,x,folder,load(folder),game[role]["events"]))
    movie.parent.mkdir(parents=True,exist_ok=True)
    cmd = ["ffmpeg","-nostdin","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
           "-s",f"{WIDTH}x{HEIGHT}","-r","20","-i","pipe:0","-an","-c:v","libx264",
           "-crf","17","-pix_fmt","yuv420p","-movflags","+faststart",str(movie)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as child:
        # Include the final delivered frame as well as the first.
        for tick in [*range(1,1197,2),1196]:
            secs = tick/20
            canvas = Image.new("RGB",(WIDTH,HEIGHT),PAPER)
            draw = ImageDraw.Draw(canvas)
            draw.text((26,15),"When the paddle touches the wall" if wide else "Can one player keep both paddles in play?",font=title,fill=INK)
            draw.text((27,68),"Same Pong game, instructions and starting frame.",font=text,fill=INK)
            draw.text((1093,68),f"{secs:04.1f} s   /   2×",font=text,fill=INK,anchor="ra")
            for heading,x,folder,frames,marks in cols:
                count,best,passes,last = board_state(marks,secs)
                draw.text((x,105),heading,font=head,fill=INK)
                key = frames[tick]
                path = folder/"pictures"/(key+".jpg")
                assert sha256(path.read_bytes()).hexdigest() == key
                with Image.open(path) as image:
                    ph=round(522*image.height/image.width) if wide else 392
                    top=147+(392-ph)//2
                    canvas.paste(image.convert("RGB").resize((522,ph),Image.Resampling.LANCZOS),(x,top))
                # Show a target only while that exact camera decision is current.
                intercept = intercepts.get(tick//4*4, {}) if x == 572 else {}
                if "side" in intercept:
                    px = x+round(522*intercept["horizontal"])
                    py = top+round(ph*intercept["vertical"])
                    inward = 1 if intercept["side"] == "left" else -1
                    draw.polygon([(px,py),(px+inward*11,py-5),(px+inward*11,py+5)],fill="#50ffae")
                for stripe in intercept.get("stripes",[]):
                    y=top+ph*stripe["vertical"]
                    half=ph*stripe["length"]/2
                    for column in stripe["columns"]:
                        xpos=x+522*column
                        draw.line((xpos,y-half,xpos,y+half),fill="#ffb725",width=2)
                if last and secs-last["t"] < 2.1:
                    word = " returned" if last["kind"]=="return" else " missed"
                    draw.text((x+510,114),last["side"].capitalize()+word,font=caption,anchor="ra",
                              fill=GREEN if last["kind"]=="return" else RED)
                draw.line((x,559,x+522,559),fill="#cbcfc7",width=2)
                for event in marks:
                    if event["t"]>secs:
                        break
                    pos = x+round(522*event["t"]/60)
                    good = event["kind"]=="return"
                    draw.line((pos,550,pos,565),fill=GREEN if good else RED,width=3)
                draw.text((x,578),f"Rally  {count}      Longest  {best}      Misses  {passes}",font=head,fill=INK)
            draw.text((27,624),"Amber lines read the paddles when an outline disappears. Green marks the predicted return." if wide else "The green marker shows where the player expects the ball to meet the receiving paddle.",font=caption,fill=INK)
            child.stdin.write(canvas.tobytes())
        child.stdin.close()
        if child.wait():
            raise RuntimeError("FFmpeg did not finish")


if __name__ == "__main__":
    render(*(Path(v).resolve() for v in sys.argv[1:]))
