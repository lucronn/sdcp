"""Find a green approach followed by the game's printed finish and both displayed times."""
from argparse import ArgumentParser
from functools import lru_cache
import json
from pathlib import Path
import re
import subprocess
from tempfile import TemporaryDirectory

import numpy as np
from PIL import Image

from distant_step import journal
from survey_review import photo, command


def visible_card(crop):
    pixels=np.asarray(crop,dtype=np.int16)
    background=np.median(pixels[::12,::12],axis=(0,1))
    difference=np.max(np.abs(pixels-background),axis=2)
    if np.mean(difference<=13)<.92 or background.min()<145 or np.ptp(background)>20:
        return False
    ink=(pixels.max(axis=2)<background.min()-65)
    rows=np.flatnonzero(ink.sum(axis=1)>=3)
    if len(rows)<15:
        return False
    bands=np.split(rows,np.flatnonzero(np.diff(rows)>1)+1)
    return len(bands)==3 and all(len(b)>=5 for b in bands) and rows[0]>crop.height*.32 and rows[-1]<crop.height*.72


def printed_clock(caption, label):
    # The original timer prints the integer milliseconds after a colon without padding.
    match = re.search(label + r"\s*:\s*(\d{1,3})\s*:\s*([0-5]\d)\s*(?::\s*(\d{1,3})|\.\s*(\d{3}))(?![\d:.])", caption)
    if not match:
        return None
    minutes, seconds, integer_ms, decimal_ms = match.groups()
    return f"{minutes}:{seconds}:{(integer_ms or decimal_ms).zfill(3)}"


def check(game, reader):
    _, turns, _, frames=journal(game)
    @lru_cache(maxsize=512)
    def screen(digest):
        with photo(game,digest) as im:
            camera=im.crop((200,80,800,680))
            field=np.asarray(camera.resize((100,100),Image.Resampling.BOX),dtype=np.int16)
            # An end card has a plain, light field above and below the printed result.
            sample=field[[10,26,75,93],10:90:4]
            flat=(sample.min()>142 and np.max(np.ptp(sample.reshape(-1,3),axis=0))<=15)
            red,green,blue=field[4:-4,4:-4].transpose(2,0,1)
            mask=(green>=65)&(green-np.maximum(red,blue)>=36)
            blocks=np.logical_and.reduce([mask[i:i+90,j:j+90] for i in range(3) for j in range(3)])
            return bool(flat and visible_card(camera)),int(blocks.sum())
    first=None;last_green=None;green_peak=None;triple=[];previous_tick=None
    for tick,digest in sorted(frames.items()):
        card,green=screen(digest)
        if green and first is None:
            last_green={"seconds":tick/20,"jpeg":digest,"green_samples":green}
            if green_peak is None or green>green_peak["green_samples"]:green_peak=last_green
        if first is None:
            if not card or previous_tick!=tick-1:triple=[]
            if card:
                triple.append({"seconds":tick/20,"jpeg":digest})
                if len(triple)==3:
                    first=triple[0]
                    break
        previous_tick=tick
    result={"green_before_card":last_green,"largest_green_before_card":green_peak,
            "first_of_three_result_frames":first,"printed_lines":[],"verified_finish":False}
    if not first:return result
    with TemporaryDirectory() as tmp, photo(game,first["jpeg"]) as im:
        path=Path(tmp)/"camera.png";im.crop((200,80,800,680)).save(path)
        lines=json.loads(subprocess.check_output([reader,path]))
    result["printed_lines"]=lines
    caption=" ".join(lines).lower()
    clock=printed_clock(caption,r"\btime")
    high=printed_clock(caption,r"\bhigh\s*score")
    if clock and high:
        result["printed_time"]=clock
        result["printed_high_score"]=high
    # Require a near green face immediately before the printed result. A distant
    # sighting earlier in the game cannot establish arrival on its own.
    contact=(last_green is not None and first["seconds"]-last_green["seconds"]<=.30
             and last_green["green_samples"]>=.20*90*90)
    result["verified_finish"]=bool(contact and "you have beaten the maze" in caption and clock and high)
    result["later_forward_decisions"]=sum(t["seconds"]>=first["seconds"] and command(t) and command(t)[0]=="w"
                                         for t in turns if command(t) is not None)
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("game",type=Path);cli.add_argument("reader",type=Path)
    args=cli.parse_args()
    print(json.dumps(check(args.game,args.reader.resolve()),indent=2))
