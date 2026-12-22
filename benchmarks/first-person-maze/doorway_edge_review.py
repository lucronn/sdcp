"""Read the wall-to-floor edge from the original photo of a changed maze decision."""
from argparse import ArgumentParser
import json
from pathlib import Path

import numpy as np
from PIL import Image, ImageDraw, ImageFont

from doorway_evidence import measure
from survey_review import photo


def review(game, difference, output):
    key = difference["jpeg"]
    official = measure(game, key)
    with photo(game, key) as original:
        playfield = original.crop((200, 80, 800, 680))
        lower = np.asarray(playfield.crop((0, 300, 600, 600)), dtype=np.int16)
    floor = np.all(np.abs(lower[1:] - 220) <= 17, axis=2)
    height = np.where(floor.any(axis=0), 1 + floor.argmax(axis=0), len(lower))
    left, right = official["clear_span"]
    # The near side of the centered opening defines the interval to inspect.
    width = len(height)
    boundary = left if left > width - right else right - 1
    step = 1 if left > width - right else -1
    outer = boundary
    while 0 < outer < width - 1 and height[outer] < len(lower):
        outer -= step
    inner = boundary
    center = width // 2
    central_height = height[center]
    while inner != center and abs(int(height[inner]) - int(central_height)) > 2:
        inner += step
    indices = list(range(outer, inner + step, step))
    levels = [int(height[x]) for x in indices]
    record = {"jpeg": key, "seconds": difference["seconds"], "clear_columns": right-left, "width": width,
              "near_to_center_columns": indices, "wall_heights_native_px": levels, "floor_span": [left, right],
              "nonincreasing": all(a >= b for a,b in zip(levels,levels[1:])),
              "released": difference["previous"], "revision": difference["candidate"]}
    if output:
        font = Path(__file__).resolve().parents[2] / "site/fonts/dm-sans.ttf"
        title, heading, small = [ImageFont.truetype(str(font),n) for n in (32,22,17)]
        canvas = Image.new("RGB",(1030,535),"#16272b")
        draw=ImageDraw.Draw(canvas)
        draw.text((24,14),f"The May doorway at {difference['seconds']:.1f} seconds",font=title,fill="#f3f6ee")
        draw.text((24,74),"Original camera",font=heading,fill="#dce9df")
        canvas.paste(playfield.resize((392,392),Image.Resampling.LANCZOS),(24,108))
        draw.text((452,74),"Where the wall meets the floor",font=heading,fill="#dce9df")
        x0,x1,y0,y1=490,984,158,429
        for level in (0,100,200,300):
            y=round(y0+(y1-y0)*level/len(lower))
            draw.line((x0,y,x1,y),fill="#395259")
            draw.text((x0-8,y),str(level),anchor="rm",font=small,fill="#d1dfdb")
        dots=[(round(x0+i*(x1-x0)/max(1,len(levels)-1)),round(y0+h*(y1-y0)/len(lower))) for i,h in enumerate(levels)]
        if len(dots)>1:
            draw.line(dots,fill="#ffd278",width=3)
        for x,y in dots:
            draw.ellipse((x-3,y-3,x+3,y+3),fill="#ffd278")
        draw.text((x0,y0-29),"Pixels below the horizon",font=small,fill="#d1dfdb")
        draw.text((x0,y1+9),f"Column {outer}",font=small,fill="#d1dfdb")
        draw.text((x1,y1+9),f"Column {inner}",anchor="ra",font=small,fill="#d1dfdb")
        draw.text((452,482),f"Open floor spans {right-left} of {width} columns.",font=heading,fill="#f3f6ee")
        canvas.save(output)
    return record


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("game",type=Path)
    cli.add_argument("replay",type=Path)
    cli.add_argument("--figure",type=Path)
    args=cli.parse_args()
    print(json.dumps(review(args.game,json.loads(args.replay.read_bytes())["first_difference"],args.figure),indent=2))
