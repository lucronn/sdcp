"""Show the balance immediately before and after a restart, then the final stock pictures."""
from argparse import ArgumentParser
from io import BytesIO
from pathlib import Path
import json
import subprocess

from PIL import Image, ImageDraw, ImageFont, ImageOps

from balances import photo, read


FONTS = Path(__file__).resolve().parents[3]/"site/fonts"
TITLE = ImageFont.truetype(str(FONTS/"dm-sans-bold.ttf"),40)
BODY = ImageFont.truetype(str(FONTS/"dm-sans.ttf"),24)
SCORE = ImageFont.truetype(str(FONTS/"dm-sans-bold.ttf"),48)
SIZE = (1120,632)
LIGHT,MUTED,GREEN,BG = "#eff5fa","#b9c7d2","#a6e5cd","#101c26"


def frame(folder,row):
    canvas = Image.new("RGB",SIZE,BG)
    pen = ImageDraw.Draw(canvas)
    pen.text((30,21),"Asteroid Capitalist",font=TITLE,fill=LIGHT)
    sec = row["seconds"]
    pen.text((1088,35),f"{int(sec//60)}:{sec%60:04.1f}  /  10:00",font=BODY,fill=MUTED,anchor="ra")
    with Image.open(BytesIO(photo(folder,row["image_sha256"]))) as game:
        assert game.size == (1600,1000)
        canvas.paste(game.resize((766,479),Image.Resampling.LANCZOS),(30,96))
        menu = row.get("menu")
        region = game.crop((688,341,912,380) if menu else (575,10,730,45))
        enlarged = ImageOps.contain(region,(270,105),Image.Resampling.LANCZOS)
        canvas.paste(enlarged,(823,215))
    pen.text((823,150),"Result card" if menu else "Cash on screen",font=BODY,fill=MUTED)
    amount = row.get("result_cash") if menu else row.get("cash")
    if type(amount) is int:
        pen.text((823,331),f"${amount:,}",font=SCORE,fill=GREEN)
    return canvas.tobytes()


def summary(report):
    canvas = Image.new("RGB",SIZE,BG)
    pen = ImageDraw.Draw(canvas)
    pen.text((45,38),"Ten minutes on the stock course",font=TITLE,fill=LIGHT)
    first = report["best_game"]
    total = report["sum_across_games"]
    for x,label,value in ((45,"Best single game",first),(564,"Across restarts",total)):
        pen.text((x,151),label,font=BODY,fill=MUTED)
        pen.text((x,199),f"${value:,}" if value is not None else "Unconfirmed",font=SCORE,fill=GREEN)
    for i,leg in enumerate(report["legs"][:9]):
        x = 45 + (i%3)*350
        y = 344 + (i//3)*60
        amount = leg["balance"]
        text = f"${amount:,}" if leg["reliable"] and amount is not None else "unconfirmed"
        pen.text((x,y),f"Game {i+1}    {text}",font=BODY,fill=LIGHT)
    pen.text((45,560),"Practice balances read from the original game pictures.",font=BODY,fill=MUTED)
    return canvas.tobytes()


def render(flight, results, output):
    rows = [json.loads(line) for line in (flight/"turns.jsonl").read_bytes().splitlines()]
    report = read(results)
    assert len(rows) == report["decisions"] and report["game_s"] == 600
    pictures = flight/"decision-pictures"
    first_card = next((i for i,row in enumerate(rows) if type(row.get("result_cash")) is int),None)
    clips = []
    if first_card is None:
        clips.append(rows[:25])
    else:
        clips.append(rows[max(0,first_card-16):first_card] + [rows[first_card]]*7 + rows[first_card+1:first_card+13])
    clips.append(rows[-17:])
    args = ["ffmpeg","-y","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24","-s","1120x632",
            "-r","5","-i","-","-an","-c:v","libx264","-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(args,stdin=subprocess.PIPE) as pipe:
        for clip in clips:
            for row in clip:
                pipe.stdin.write(frame(pictures,row))
        card = summary(report)
        for _ in range(20):
            pipe.stdin.write(card)
        pipe.stdin.close()
        if pipe.wait():
            raise RuntimeError("Could not encode the stock flight")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for field in ("flight","results","output"):
        cli.add_argument(field,type=Path)
    args = cli.parse_args()
    render(args.flight,args.results,args.output)
