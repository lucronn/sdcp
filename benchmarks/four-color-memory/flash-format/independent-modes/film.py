"""Compare the selected and experimental notebooks on the first registered Easy game."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from audit_camera import GOAL, HERE, controls_for, read, read_game

WIDTH, HEIGHT = 1200, 700
PAPER, INK, GREEN = "#f7f5ef", "#152b33", "#126345"


@lru_cache
def font(size, bold=False):
    name = "dm-sans-bold.ttf" if bold else "dm-sans.ttf"
    return ImageFont.truetype(str(HERE.parents[3] / "site/fonts" / name), size)


@lru_cache(maxsize=65)
def photo(path):
    with Image.open(path) as im:
        return im.resize((552,404),Image.Resampling.LANCZOS)


def render(root, output):
    case = read(HERE / "results.json")["cases"]["easy"]
    old, new = case["selected"], case["trial"]
    assert old["opening"] == new["opening"]
    move = new["opening_pads"]["red"][1] - new["round_pads"]["1"]["red"][1]
    assert move > 0
    streams = {}
    for role in ("selected", "trial"):
        folder = root / ("easy-" + role)
        frames = read_game(folder, GOAL, controls_for("easy"))[0]
        streams[role] = (dict(frames), folder / "pictures")
    third = new["rounds"][2]
    assert third["completed"] and third["format"] == "full replay"
    output.parent.mkdir(exist_ok=True, parents=True)
    command = ["ffmpeg", "-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24",
               "-s",f"{WIDTH}x{HEIGHT}","-r","24","-i","pipe:0","-an","-c:v","libx264",
               "-preset","fast","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as encoder:
        for i in range(16*24):
            elapsed = i / 24
            if elapsed < 2:
                frame = 1
            elif elapsed < 5:
                frame = 1 + int((elapsed-2)*12)
            elif elapsed < 13:
                frame = third["first"] + int((elapsed-5)*10)
            else:
                frame = 596
            canvas = Image.new("RGB",(WIDTH,HEIGHT),PAPER)
            draw = ImageDraw.Draw(canvas)
            draw.text((27,14),"What happens when the controls move?",font=font(44,True),fill=INK)
            draw.text((29,78),"One author's game. Same seed, opening picture and 30 seconds.",font=font(24),fill=INK)
            for x,role,label in ((28,"selected","Released player"),(620,"trial","New player")):
                draw.text((x,132),label,font=font(26,True),fill=INK)
                camera,folder = streams[role]
                canvas.paste(photo(folder/(camera[frame]+".jpg")),(x,179))
                if role=="trial":
                    for receipt in new["actions"]:
                        if receipt["applied"] <= frame < receipt["applied"]+4:
                            point = receipt["point"]
                            cx,cy = x+point["x"]*552/1366,179+point["y"]*404/1000
                            draw.ellipse((cx-12,cy-12,cx+12,cy+12),outline="white",width=3)
            if elapsed < 2:
                caption = "Both are asked to click Easy Mode and repeat the flashes."
            elif elapsed < 5:
                caption = ("The new player clicks the printed button." if frame<10 else
                           f"The board jumps {move} pixels up. The new player finds all four colors again.")
            elif elapsed < 13:
                shown = [cue["pads"][0] for cue in third["cues"] if cue["first"]<=frame]
                returned = [a["target"] for a in third["answers"] if a["applied"]<=frame]
                if returned:
                    caption = "Player clicks   " + "  ·  ".join(returned)
                else:
                    caption = "Game flashes   " + ("  ·  ".join(shown) or "…")
            else:
                caption = f'After 30 seconds   ·   Released {old["completed"]} rounds   ·   New {new["completed"]} rounds'
            draw.text((28,606),caption,font=font(26,True),fill=GREEN)
            draw.text((29,655),f"Original game clock  {frame/20:.2f} s     |     Rings mark acknowledged clicks.",
                      font=font(18),fill=INK)
            encoder.stdin.write(canvas.tobytes())
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Video encoder failed.")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("output",type=Path)
    args = cli.parse_args()
    render(args.records,args.output)
