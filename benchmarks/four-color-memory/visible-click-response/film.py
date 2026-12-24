"""Compare the same remembered sequence, then the two-minute finish on the original clocks."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont

HERE = Path(__file__).resolve().parent
FONTS = HERE.parents[2] / "site/fonts"
ROLES = ("previous", "trial")
PAPER, INK, MUTED, TEAL = "#f4f2ea", "#162d31", "#486268", "#00664e"


@lru_cache(maxsize=12)
def font(size, bold=False):
    return ImageFont.truetype(str(FONTS / ("dm-sans-bold.ttf" if bold else "dm-sans.ttf")), size)


@lru_cache(maxsize=250)
def picture(path):
    with Image.open(path) as image:
        return image.convert("RGB").resize((536,348), Image.Resampling.LANCZOS)


def render(root, scored, case, destination):
    games = json.loads(scored.read_bytes())[case]
    last_common = min(row["verified_rounds"] for row in games.values())
    if last_common < 2:
        raise ValueError("A multi-click round is required")
    level = min(12, last_common)
    frames, dirs, rounds = {}, {}, {}
    for role in ROLES:
        dirs[role] = root / (case + "-" + role)
        packets = json.loads((dirs[role]/"pictures.json").read_bytes())
        frames[role] = {round(t*20): key for packet in packets for t,key in packet["recent"]}
        rounds[role] = games[role]["audit"]["rounds"][level-1]
    assert [a["target"] for a in rounds["previous"]["answers"]] == [a["target"] for a in rounds["trial"]["answers"]]
    initial = {role: rounds[role]["answers"][0]["requested"] for role in ROLES}
    duration = max(r["answers"][-1]["requested"] - initial[role] for role,r in rounds.items())
    destination.parent.mkdir(parents=True,exist_ok=True)
    command = ["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1140x636","-r","20",
               "-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","20","-pix_fmt","yuv420p",
               "-movflags","+faststart",str(destination)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i in range(20*20):
            sec = i / 20
            detail = sec < 13
            elapsed = max(0, min(duration + 4, int((sec-1)*(duration+4)/10)))
            tick = max(1, min(max(frames["trial"]), round(1+(sec-13)*max(frames["trial"])/4)))
            canvas = Image.new("RGB",(1140,636),PAPER)
            draw = ImageDraw.Draw(canvas)
            title = "When can the player click again?" if detail else "Same two-minute clock"
            draw.text((24,12),title,font=font(41,True),fill=INK)
            sub = (f"Level {level}   ·   Same sequence, synchronized to the first click" if detail
                   else "Original game clocks aligned   ·   Final standings count photographed advances")
            draw.text((26,71),sub,font=font(22),fill=MUTED)
            for j,role in enumerate(ROLES):
                x = 24 + j*556
                draw.text((x,120),("Wait for the light to go out","Continue from the confirmed click")[j],
                          font=font(24,True),fill=INK)
                t = initial[role] + elapsed if detail else tick
                photo = picture(dirs[role]/"pictures"/(frames[role][t]+".jpg"))
                canvas.paste(photo,(x,162))
                row = games[role]
                if detail:
                    answers = rounds[role]["answers"]
                    count = sum(a["applied"]<=t for a in answers)
                    text = f"{count} of {level} clicks applied"
                    last_pair = next((step for step in reversed(row["rounds"][level-1]["transitions"])
                                      if step["frame"] <= t), None)
                    detail_text = f'First request went to {answers[0]["target"]}.'
                    if last_pair:
                        condition = "was still lit" if last_pair["earlier_still_lit"] else "had cleared"
                        detail_text = f'{last_pair["next"].title()} requested. {last_pair["earlier"].title()} {condition}.'
                    recent = next((a for a in reversed(answers) if a["applied"]<=t),None)
                    if recent and t-recent["applied"]<5:
                        pt = recent["point"]
                        px,py = x+pt["x"]*536/1512,162+pt["y"]*348/982
                        draw.ellipse((px-11,py-11,px+11,py+11),outline="#ffffff",width=3)
                else:
                    reached = sum(r["completed"] and r["last"]<t for r in row["audit"]["rounds"])
                    text = f"{reached} completed rounds"
                    detail_text = f"Game clock  {t/20:.2f} s"
                draw.text((x,524),text,font=font(29,True),fill=TEAL if j else INK)
                draw.text((x,570),detail_text,font=font(21),fill=MUTED)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("The video encoder failed")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("records",type=Path)
    parser.add_argument("scores",type=Path)
    parser.add_argument("case")
    parser.add_argument("destination",type=Path)
    args = parser.parse_args()
    render(args.records,args.scores,args.case,args.destination)
