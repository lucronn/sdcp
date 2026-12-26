"""Illustrate measured reply clocks, then replay the two original camera strips at game speed."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import math
from pathlib import Path
from runpy import run_path
import subprocess

from PIL import Image, ImageDraw
from run import CRATES, ROLES, lines, read_json, write

movie = run_path(str(CRATES / "movie.py"))
font = movie["label_font"]


@lru_cache(maxsize=96)
def picture(path):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    with Image.open(path) as source:
        return source.convert("RGB").resize((496,416), Image.Resampling.LANCZOS)


def camera(folder):
    frames = movie["pictures"](folder)
    for request in lines(folder / "camera-requests.jsonl"):
        for elapsed, digest in request["history"]:
            tick = round(elapsed * 20)
            path = folder / "pictures" / (digest + ".jpg")
            assert frames.setdefault(tick, path) == path
    return frames


def film(pair_folder, host, out, receipt):
    pair = read_json(pair_folder / "result.json")
    case = pair["pair"].split("-")[0]
    runs = pair["runs"]
    frames = {role:camera(pair_folder / f"{case}-{role}") for role in ROLES}
    common_first = min(frames["previous"].keys() & frames["candidate"].keys())
    assert frames["previous"][common_first].stem == frames["candidate"][common_first].stem
    clock = {r:runs[r]["first"]["reply_ms"] for r in ROLES}
    assert all(runs[r]["first"]["frame"] == 4 for r in ROLES)
    bound = max(50, math.ceil(max(clock.values()) / 25) * 25)
    stop = min(240, max(runs[r]["win"]["frame"] if runs[r]["win"] else 240 for r in ROLES))
    title, header, label, small = font(42,True),font(29,True),font(23),font(19)
    bg, ink, mute, green, ochre = "#f5f2e9","#162b2a","#455c59","#137459","#995324"
    names = ("Loads rules on the first turn","Loads rules during startup")
    out.parent.mkdir(parents=True,exist_ok=True)
    command = ["ffmpeg","-y","-hide_banner","-loglevel","error","-f","rawvideo","-pix_fmt","rgb24",
               "-s","1120x704","-r","20","-i","-","-an","-c:v","libx264","-preset","veryfast",
               "-crf","18","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as proc:
        def canvas():
            im = Image.new("RGB",(1120,704),bg)
            return im,ImageDraw.Draw(im)

        for tick in range(108):
            im,d = canvas()
            d.text((34,23),"How long until the first reply?",font=title,fill=ink)
            d.text((36,83),"Both players received this opening picture.",font=label,fill=mute)
            im.paste(picture(frames["previous"][common_first]),(36,163))
            elapsed = min(tick / 70,1) * bound
            for i,role in enumerate(ROLES):
                x,y = 565,184 + 171*i
                color = (ochre,green)[i]
                d.text((x,y),names[i],font=header,fill=ink)
                d.rectangle((x,y+55,x+510,y+73), fill="#dce0d6")
                width = round(510 * min(elapsed,clock[role]) / bound)
                if width:
                    d.rectangle((x,y+55,x+width,y+73),fill=color)
                caption = f"Reply received   {clock[role]:.1f} ms" if elapsed >= clock[role] else "Waiting for reply"
                d.text((x,y+89),caption,font=label,fill=color)
            d.text((36,640),f"{host} practice   /   Warehouse {case}   /   Request-to-reply time shown in slow motion",font=small,fill=mute)
            proc.stdin.write(im.tobytes())
        for tick in range(common_first,stop+1):
            im,d = canvas()
            d.text((34,22),"Did it make the next turn?",font=title,fill=ink)
            d.text((36,85),f"Original game clock   {tick/20:.2f} s",font=label,fill=mute)
            for i,role in enumerate(ROLES):
                x = 36 + 548*i
                d.text((x,145),names[i],font=header,fill=ink)
                times = frames[role]
                im.paste(picture(times[tick]),(x,201))
                game = runs[role]
                if tick >= 8:
                    missed = 8 in game["missing_frames"]
                    d.text((x,633),"Turn 2 missed" if missed else "Turn 2 answered",font=label,fill=ochre if missed else green)
                if game["win"] and tick >= game["win"]["frame"]:
                    d.text((x+496,633),f"Won at {game['win']['seconds']:.1f} s",font=label,fill=green,anchor="rt")
            data = im.tobytes()
            for _ in range(35 if tick == stop else 1):
                proc.stdin.write(data)
        proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Film encoding failed")
    write(receipt, dict(host=host, pair=pair["pair"], opening=frames["previous"][common_first].stem,
                        first_reply_ms=clock, last_game_frame=stop, sha256=sha256(out.read_bytes()).hexdigest()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("pair_folder", type=Path)
    p.add_argument("host")
    p.add_argument("output", type=Path)
    p.add_argument("receipt", type=Path)
    a = p.parse_args()
    film(a.pair_folder, a.host, a.output, a.receipt)
