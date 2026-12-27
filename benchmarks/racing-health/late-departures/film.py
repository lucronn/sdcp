"""Show the first steering change and each subsequent scoring frame on the public road."""
from functools import lru_cache
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from urllib.request import urlopen

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2]/"site/fonts"
ROLES = ("selected", "trial")
PAPER = "#f6f5ee"
DIM = "#a8b6bc"
MINT = "#86efc1"
VIOLET = "#ccb5ff"
BACKGROUND = "#10171d"


@lru_cache(maxsize=18)
def font(size, bold=False):
    face = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(FONTS/face), size)


def read(path):
    return json.loads(path.read_bytes())


def camera_frames(archive, start):
    with urlopen(archive["url"], timeout=120) as response:
        blob = response.read()
    assert sha256(blob).hexdigest() == archive["sha256"]
    wanted = set(range(start-32, start+20)) | {11996}
    frames = {}
    with tarfile.open(fileobj=BytesIO(blob), mode="r:gz") as data:
        for role in ROLES:
            base = role+"/off_line/"
            packets = json.load(data.extractfile(base+"pictures.json"))
            keys = {round(s*20): digest for p in packets for s, digest in p["recent"]}
            for frame in sorted(wanted):
                digest = keys[frame]
                jpeg = data.extractfile(base+"pictures/"+digest+".jpg").read()
                assert sha256(jpeg).hexdigest() == digest
                frames[role,frame] = jpeg
    return frames


def picture(images, start, tick, scene, card):
    page = Image.new("RGB", (1280, 720), BACKGROUND)
    draw = ImageDraw.Draw(page)

    def text(x, y, words, size, color=PAPER, bold=False, anchor="lt"):
        draw.text((x,y), words, fill=color, font=font(size,bold), anchor=anchor)

    text(40, 27, "SDCP", 23, MINT, True)
    text(126, 29, "OFF LINE    /    PUBLIC PRACTICE", 18, DIM, True)
    clock = "FINAL PICTURE" if scene == "finish" else f"{tick/20:.2f} s"
    text(1239, 27, clock, 23, DIM, True, "rt")
    title = {
        "approach": "The car scores while the line is green.",
        "spot": "The tracker put the car ten pixels too far left.",
        "hold": "The line was green. The new driver held still.",
        "slow": "Watch the line as the right turn takes effect.",
        "loss": "One correction cost seven scoring frames.",
        "finish": "Ten minutes on the same course",
    }[scene]
    text(38, 67, title, 40, PAPER, True)
    for side, role in enumerate(ROLES):
        x = 40+610*side
        draw.rounded_rectangle((x,137,x+589,604),radius=14,fill="#1d272e")
        text(x+21,157,("Released driver","With the stripe check")[side],25,PAPER,True)
        image, stripe, points = images[role,tick]
        if scene == "finish":
            board = image.resize((340,340),Image.Resampling.NEAREST)
            page.paste(board,(x+125,200))
            assert card["scores"][side] == points
            text(x+295,560,f"{points:,} points",27,PAPER,True,"mt")
            continue
        board = image.crop((72,188,184,256)).resize((560,340),Image.Resampling.NEAREST)
        bx, by = x+15, 200
        page.paste(board,(bx,by))
        if scene in ("spot", "hold"):
            observed = side == 0
            px = bx + (118-72)*5 if observed else bx+280
            color = "#8d3921" if observed else "#10553e"
            label = "Car estimate" if observed else "Scoring line"
            draw.rounded_rectangle((px-89,by+42,px+89,by+86),10,fill=color)
            text(px,by+55,label,20,"white",True,"mt")
            draw.line((px,by+86,px,by+200),fill=color,width=3)
            draw.polygon([(px-9,by+198),(px+9,by+198),(px,by+211)],fill=color)
        if scene == "approach":
            line = "On the stripe" if stripe == "green" else "Approaching the turn"
        elif scene in ("spot", "hold"):
            line = ("Steer right for two ticks", "Hold position")[side]
        else:
            line = {"green":"Scoring", "purple":"Off the stripe", None:"Line obscured"}[stripe]
        text(x+20,561,line,23,PAPER,True)
        if stripe:
            color = MINT if stripe == "green" else VIOLET
            text(x+570,562,stripe.upper(),20,color,True,"rt")
    if scene in ("slow","loss"):
        for side,role in enumerate(ROLES):
            for i in range(20):
                color = "#35434a"
                if tick >= start+i:
                    color = {"green":MINT,"purple":VIOLET,None:DIM}[images[role,start+i][1]]
                x = 55 + 610*side + i*28
                draw.rounded_rectangle((x,621,x+23,636),4,fill=color)
        text(640,661,"Each block is one game frame. Seven frames last 0.35 seconds.",23,DIM,False,"mt")
    else:
        caption = {
            "approach":"Both drivers have made the same moves for over six minutes.",
            "spot":"The blue spray overlaps the car. The tracker puts its center outside the car.",
            "hold":"At this speed, the obstacles on screen pass before the next move starts.",
            "finish":f'Frames on green     {card["green"][0]:,}   /   {card["green"][1]:,}                 Crashes     {card["crashes"][0]}   /   {card["crashes"][1]}',
        }[scene]
        text(640,646,caption,24,DIM,False,"mt")
    return page


def render(source, kit, output):
    sys.path[:0] = [str(source),str(kit)]
    from agent import track_image
    from race_score import read_race_score, read_racing_line

    folder = HERE/"results/stock"
    change = read(folder/"stripe-difference.json")
    runs = [read(folder/(role+"-off_line.json"))["race"] for role in ROLES]
    card = dict(scores=[r["score"]["value"] for r in runs], green=[r["stripe"]["green"] for r in runs],
                crashes=[len(r["crash_scores"]) for r in runs])
    old = read(HERE/"diagnosis.json")["selected"]["first"]
    start = change["first_changed_command"]
    assert start == old["frame"] and old["image"] == change["picture_at_change"]
    assert change["commands"] == [old["recorded"],old["revised"]]
    raw = camera_frames(read(folder/"off_line-archive.json"), start)
    images = {}
    for key, jpeg in raw.items():
        image = track_image(jpeg)
        screen, score = read_race_score(image)
        assert screen == "racing"
        images[key] = image, read_racing_line(image), score
    assert all(raw[role,start] == raw["selected",start] for role in ROLES)
    purple = [t for t in range(start,start+20) if images["selected",t][1]=="purple"]
    assert purple == list(range(start+6,start+13))
    assert all(images["trial",t][1]=="green" for t in purple)
    scenes = [("approach",tick,1) for tick in range(start-32,start)]
    scenes.extend([("spot",start,62),("hold",start,58)])
    for tick in range(start,start+20):
        scenes.append(("slow",tick,6))
        if tick == purple[-1]:
            scenes.append(("loss",tick,43))
    scenes.append(("finish",11996,67))
    output.parent.mkdir(parents=True,exist_ok=True)
    command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720","-r","20",
               "-i","-","-an","-c:v","libx264","-threads","2","-preset","veryfast","-crf","16",
               "-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for scene,tick,repeats in scenes:
            frame = picture(images,start,tick,scene,card).tobytes()
            for _ in range(repeats):
                encoder.stdin.write(frame)
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not encode camera comparison")
    total = sum(r for _,_,r in scenes)
    return dict(sha256=sha256(output.read_bytes()).hexdigest(), bytes=output.stat().st_size, frames=total,
                seconds=total/20, fps=20, first_changed_action=start, purple_frames=purple,
                decision_jpeg=old["image"], scores=card["scores"], green=card["green"])


if __name__ == "__main__":
    print(json.dumps(render(*(Path(arg).resolve() for arg in sys.argv[1:])),indent=2))
