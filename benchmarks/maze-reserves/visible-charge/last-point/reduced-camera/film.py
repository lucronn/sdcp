"""Show the original game, the ambiguous staircase and measured costs of reading it."""
import argparse
import gzip
from io import BytesIO
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw

HERE = Path(__file__).resolve().parent
TEN = HERE.parents[3] / "maze-flower-approach/shared-arrow/ten-minutes"
sys.path.insert(0, str(TEN))
from audit import ledger
from camera_stream import frames

art = run_path(str(TEN / "film.py"))
font, scene = art["font"], art["scene"]
FG, MUTED, PANEL = art["FG"], art["DIM"], art["PANEL"]
GREEN, BLUE = "#92e9b2", "#aed1ff"
FPS = 10


def label(draw, point, words, size, color=FG, bold=False):
    draw.text(point, words, font=font(size, bold), fill=color)


def play(camera, source, kit, destination):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    import jpeg_rows

    stats = json.loads((HERE / "results.json").read_bytes())
    trace = json.loads((HERE / "tile-reads.json").read_bytes())
    event = trace["exact_tiles"][0]
    turn, index = event["frame"], event["tile"]
    with gzip.open(camera.parent/"evidence/round-1/tile/states.json.gz", "rt") as saved:
        reduced_by_frame = {record["frame"]: record["reduced"] for record in json.load(saved)}
    selected = {}
    for row, jpeg in frames(camera / "decisions.zst", ledger(camera)):
        if turn-52 <= row["frame"] <= turn+68:
            selected[row["frame"]] = row, jpeg
    row, jpeg = selected[turn]
    small = jpeg_rows.read_frame(jpeg,1600,1000,2)
    board = jpeg_rows.MazeBoardFilter.create_half().read(small,pixels=True)
    y, x = divmod(index,30)
    reduced = Image.frombytes("RGB",(720,480),board).crop((24*x,24*y,24*x+24,24*y+24))
    original = Image.frombytes("RGB",(24,24),jpeg_rows._maze_tile(jpeg,index))
    from hashlib import sha256
    if sha256(original.tobytes()).hexdigest() != event["sha256"]:
        raise ValueError("Different original square")
    for tile, category in ((reduced,"#"),(original,">")):
        levels = agent.rgb_coverage(agent.rgb_reader()[1],tile.tobytes(),24,24,1,1,b"1",agent.dungeon_mask_bytes(),6,())
        if agent.dungeon_classes(levels) != [category]:
            raise ValueError("Unexpected staircase classification")

    destination.parent.mkdir(parents=True,exist_ok=True)
    command = ["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s","1280x720",
               "-r",str(FPS),"-i","-","-an","-c:v","libx264","-preset","veryfast","-crf","19",
               "-pix_fmt","yuv420p","-movflags","+faststart",str(destination)]
    with subprocess.Popen(command,stdin=subprocess.PIPE) as movie:
        def hold(canvas, n):
            data = canvas.tobytes()
            for _ in range(n):
                movie.stdin.write(data)

        marked = {(ev["frame"],ev["tile"]) for ev in trace["exact_tiles"]}
        for frame,(obs,raw) in selected.items():
            canvas,d = scene("Can the player still see the stairs?", "Original contest footage  ·  Blarglike daily maze")
            with Image.open(BytesIO(raw)) as photo:
                photo = photo.convert("RGB").resize((800,500),Image.Resampling.LANCZOS)
            canvas.paste(photo,(40,151))
            hud = obs.get("hud") or {}
            if hud.get("floor") == 7:
                tx=(800-30*500/22)/2+x*500/22
                ty=(500-20*500/22)/2+y*500/22
                d.rectangle((40+tx-2,151+ty-2,40+tx+500/22+2,151+ty+500/22+2),outline=GREEN,width=3)
            d.rounded_rectangle((865,151,1235,651),radius=10,fill=PANEL)
            label(d,(890,177),f"{obs['seconds']:.1f} s",43,FG,True)
            label(d,(890,252),f"Floor {hud.get('floor','—')}",31)
            label(d,(890,302),f"Score {hud.get('score','—')}",31)
            label(d,(890,385),"Board source",27,BLUE,True)
            dimensions = "800 × 500 pixels" if reduced_by_frame[frame] else "1600 × 1000 pixels"
            label(d,(890,432),dimensions,28)
            if (frame,index) in marked:
                label(d,(890,508),"Stairs checked",30,GREEN,True)
                label(d,(890,555),"in the original",26)
            hold(canvas,2)

        canvas,d = scene(f"What changed at {row['seconds']:.1f} seconds?", "Same staircase. Two readings of the same JPEG.")
        for side,(tile,title,result,color) in enumerate(((reduced,"Half-size picture","Read as a wall",BLUE),
                                                       (original,"One original square","Read as stairs",GREEN))):
            x0=45+610*side
            d.rounded_rectangle((x0,155,x0+575,595),radius=10,fill=PANEL)
            label(d,(x0+25,177),title,36,color,True)
            canvas.paste(tile.resize((240,240),Image.Resampling.NEAREST),(x0+165,253))
            label(d,(x0+25,524),result,34,FG,True)
        label(d,(45,632),"The player checked this 24 × 24 square before choosing its move.",30)
        hold(canvas,55)

        canvas,d=scene("What did one square buy?", "999 recorded turns  ·  same pictures and moves  ·  whole-decision CPU")
        for i,(host,title) in enumerate((("mac","Mac"),("ubuntu","Ubuntu"))):
            x0=45+610*i
            data=stats[host]["nov12"]["summaries"]
            d.rounded_rectangle((x0,166,x0+575,492),radius=10,fill=PANEL)
            label(d,(x0+26,188),title,36,BLUE,True)
            label(d,(x0+26,254),f"{data['tile']['cpu_saved_pct']:.1f}% less CPU",51,GREEN,True)
            label(d,(x0+26,361),f"{data['release']['total_ms']/1000:.2f} → {data['tile']['total_ms']/1000:.2f} seconds",34)
        old=json.loads((HERE/"release-reads.json").read_bytes())["calls"]["read_rgb_source"]
        new=trace["calls"]["read_rgb_source"]
        label(d,(46,540),f"Full-size RGB reads fell from {old} to {new}.",37,FG,True)
        label(d,(46,612),"Two held-out recordings also matched every move and board reading.",27,MUTED)
        hold(canvas,55)
        movie.stdin.close()
        if movie.wait():
            raise RuntimeError("Could not encode maze film")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("camera","source","kit","destination"):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    play(args.camera.resolve(),args.source.resolve(),args.kit.resolve(),args.destination.resolve())
