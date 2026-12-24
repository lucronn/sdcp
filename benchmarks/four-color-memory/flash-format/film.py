"""Show the second round of three identical-looking boards on their original shared clock."""
from argparse import ArgumentParser
from functools import lru_cache
from pathlib import Path
import subprocess

from PIL import Image, ImageDraw, ImageFont
from measure import HERE, read, read_game, GOAL

CASES = ["only-new","show-all","ambiguous"]
TITLES = ["One new pad", "The full pattern", "One matching pad"]
INK, PAPER, GREEN = "#182b30","#f4f2eb","#17634a"


@lru_cache
def font(size, bold=False):
    return ImageFont.truetype(str(HERE.parents[2]/"site/fonts"/("dm-sans-bold.ttf" if bold else "dm-sans.ttf")),size)


@lru_cache(maxsize=90)
def photo(path):
    with Image.open(path) as im:
        return im.resize((322,282),Image.Resampling.LANCZOS)


def render(root, output):
    result = read(HERE/"results.json")
    assert result["controlled_clear_passed"] and result["ambiguous_passed"]
    cameras = {c:dict(read_game(root/(c+"-trial"),GOAL)[0]) for c in CASES}
    trial = {c:result["cases"][c]["trial"] for c in CASES}
    assert len({v["opening"] for v in trial.values()}) == 1
    output.parent.mkdir(parents=True,exist_ok=True)
    cmd=["ffmpeg","-loglevel","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1110x596",
         "-r","24","-i","pipe:0","-an","-c:v","libx264","-preset","fast","-crf","18",
         "-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd,stdin=subprocess.PIPE) as proc:
        for i in range(12*24):
            final=i>=9*24
            tick=596 if final else min(140,1+int(i/24*16))
            canvas=Image.new("RGB",(1110,596),PAPER)
            d=ImageDraw.Draw(canvas)
            d.text((28,15),"Which pattern is the game showing?",font=font(41,True),fill=INK)
            d.text((30,76),"Each board asked the same player to repeat the growing pattern.",
                   font=font(24),fill=INK)
            for j,c in enumerate(CASES):
                x=28+j*361
                d.text((x,139),TITLES[j],font=font(26,True),fill=INK)
                canvas.paste(photo(root/(c+"-trial")/"pictures"/(cameras[c][tick]+".jpg")),(x,184))
                row=trial[c]["rounds"][1]
                if final:
                    note=f'{trial[c]["completed"]} rounds completed'
                elif tick>row["last"]:
                    note="Second round completed"
                elif tick<row["first"]:
                    note="Same opening round"
                elif tick<row["cues"][0]["end"]:
                    note="Watching the second round"
                elif j==2:
                    note="Both rules still fit. Wait."
                elif row["accepted"] and tick>=row["accepted"][0]["request"]:
                    note="Answering the pattern"
                else:
                    note="Waiting for another cue"
                d.text((x,486),note,font=font(21,True),fill=GREEN)
            d.line((28,529,1078,529),fill="#b6c4be")
            d.text((28,549),"After 30 seconds" if final else f"Original game clock   {tick/20:.2f} s",
                   font=font(22),fill=INK)
            proc.stdin.write(canvas.tobytes())
        proc.stdin.close()
        if proc.wait():
            raise RuntimeError("Video encoder failed")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("records",type=Path)
    cli.add_argument("output",type=Path)
    args=cli.parse_args()
    render(args.records,args.output)
