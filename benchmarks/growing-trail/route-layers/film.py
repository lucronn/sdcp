"""Show the two real route searches on one measured camera turn."""
import argparse
import gzip
from hashlib import sha256
from io import BytesIO
import json
import linecache
from pathlib import Path
from runpy import run_path
import subprocess
import sys

from PIL import Image, ImageDraw

from benchmark import HERE, TRAIL, digest, read, runtime, save
from compare_boards import module
sys.path.append(str(TRAIL))
from measure_trail import contents

font = run_path(str(TRAIL.parent/"crate-pushing/movie.py"))["label_font"]
NAMES = ("Right", "Down", "Left", "Up")
SIZE = (1120, 650)
TOP, SIDE, CELL = 176, 350, 14
INK, MUTED, PAPER = "#132d35", "#48616a", "#f4f3ec"


def work_for(route, args, pattern, variable):
    visits = []
    def record(frame, event, arg):
        if frame.f_code is route.__code__:
            if event == "line" and linecache.getline(frame.f_code.co_filename, frame.f_lineno).strip() == pattern:
                value = frame.f_locals[variable]
                if not visits or value != visits[-1]:
                    visits.append(value)
            return record
    previous = sys.gettrace()
    sys.settrace(record)
    try:
        answer = route(*args)
    finally:
        sys.settrace(previous)
    return answer, visits


def example(files, trace, previous, candidate):
    old = module(runtime(previous)/"growing_trail.py", "movie_old_trail").route
    new = module(runtime(candidate)/"growing_trail.py", "movie_new_trail").route
    replies = {r["frame"]:r for r in map(json.loads,files["turns.jsonl"].splitlines())}
    for frame, head, heading, body, food, size, wrap, expected in trace["calls"]:
        row = replies[frame]
        if row["tool"] != "press_key" or expected is None or row["params"]["key"] != "Arrow"+NAMES[expected]:
            continue
        args = (tuple(head), heading, set(map(tuple,body)), tuple(food), tuple(size), wrap)
        a, squares = work_for(old, args, "for direction in order:", "cell")
        if len(squares) < 180:
            continue
        b, layers = work_for(new, args, "if layer & targets:", "layer")
        assert a == b == expected and len(layers) >= 2
        rings = [[(k%size[0],k//size[0]) for k in range(size[0]*size[1]) if mask & (1<<k)] for mask in layers]
        return dict(frame=frame, head=head, food=food, direction=NAMES[a], squares=squares, layers=rings,
                    picture=row["image_sha256"], action=row["params"], archive=trace["archive"])
    raise ValueError("No recorded turn meets the illustrated search size")


def render(previous, candidate, evidence, output, receipt):
    archive = TRAIL/"vacated/trial-wide.tar.xz"
    files = contents(archive)
    trace = json.loads(gzip.decompress((evidence/"wide-positions.json.gz").read_bytes()))
    assert trace["archive"] == digest(archive)
    view = example(files,trace,previous,candidate)
    stats = read(evidence/"timing.json")["boards"]["wide"]
    assert stats["equivalent"]
    med = stats["medians"]
    frame = view["frame"]
    records = json.loads(files["pictures.json"])
    pictures = {round(t*20):key for p in records for t,key in p["recent"]}
    assert pictures[frame] == view["picture"]
    samples = []
    for tick in range(180):
        if tick < 25:
            source = frame - (25-tick)
        elif tick < 131:
            source = frame
        else:
            source = frame + tick-131
        samples.append(source)
    assert all(t in pictures for t in samples)
    output.parent.mkdir(parents=True, exist_ok=True)
    fonts = {n:font(n, n in (40,25,30)) for n in (14,17,20,25,30,40)}
    def label(draw, pos, text, size, color=INK):
        draw.text(pos, text, fill=color, font=fonts[size])
    cmd = ["ffmpeg","-hide_banner","-loglevel","error","-y","-f","rawvideo","-pixel_format","rgb24",
           "-video_size","1120x650","-framerate","18","-i","-","-an","-c:v","libx264","-crf","19",
           "-preset","veryfast","-pix_fmt","yuv420p","-movflags","+faststart",str(output)]
    with subprocess.Popen(cmd, stdin=subprocess.PIPE) as movie:
        for tick, source in enumerate(samples):
            im = Image.new("RGB", SIZE, PAPER)
            d = ImageDraw.Draw(im)
            label(d,(28,18),"One Snake turn, two searches",40)
            label(d,(30,78),"Both players chose "+view["direction"]+". The overlays show how each one found it.",20,MUTED)
            label(d,(30,132),"One square at a time",25)
            label(d,(420,132),"One distance at a time",25)
            jpeg = files["pictures/"+pictures[source]+".jpg"]
            assert sha256(jpeg).hexdigest() == pictures[source]
            with Image.open(BytesIO(jpeg)) as shot:
                x,y=(shot.width-400)//2,(shot.height-400)//2
                camera = shot.convert("RGB").crop((x,y,x+400,y+400)).resize((SIDE,SIDE),Image.Resampling.LANCZOS)
            progress = max(0,min(1,(tick-30)/75))
            square_count = int(len(view["squares"])*progress)
            layer_count = int(len(view["layers"])*progress)
            for x, cells, color in ((30,view["squares"][:square_count],(251,169,62,135)),
                                    (420,[c for ring in view["layers"][:layer_count] for c in ring],(56,199,205,140))):
                panel = camera.copy()
                overlay = ImageDraw.Draw(panel,"RGBA")
                if 25 <= tick < 131:
                    for c,r in cells:
                        overlay.rectangle((c*CELL+1,r*CELL+1,(c+1)*CELL-2,(r+1)*CELL-2),fill=color)
                    for (c,r), ink in ((view["head"],"#ffffff"),(view["food"],"#ff635d")):
                        overlay.rectangle((c*CELL,r*CELL,(c+1)*CELL-1,(r+1)*CELL-1),outline=ink,width=2)
                im.paste(panel,(x,TOP))
            label(d,(30,540),f"{square_count} squares removed from the queue",17)
            label(d,(420,540),f"{layer_count} distance layers checked",17)
            label(d,(808,132),"Ten-minute replay",25)
            label(d,(808,190),"Route-search CPU",17,MUTED)
            label(d,(808,220),f"{med['previous']['route_ns']/1e6:.0f} to {med['candidate']['route_ns']/1e6:.0f} ms",30)
            label(d,(808,292),"Complete player CPU",17,MUTED)
            label(d,(808,322),f"{med['previous']['step_ns']/1e9:.2f} to {med['candidate']['step_ns']/1e9:.2f} s",30)
            label(d,(808,401),"Matching decisions",17,MUTED)
            label(d,(808,430),"2,999 of 2,999",25)
            label(d,(808,485),"Mac · median of 3 runs",14,MUTED)
            status = "Search shown in slow motion" if 25 <= tick < 131 else "Recorded gameplay"
            label(d,(30,602),f"{status}   /   game clock {source/20:.2f} s",17,MUTED)
            movie.stdin.write(im.tobytes())
        movie.stdin.close()
        if movie.wait():
            raise RuntimeError("Could not encode the comparison")
    fields = {k:v for k,v in view.items() if k not in ("squares","layers")}
    save(receipt, dict(**fields, queue_pops=len(view["squares"]), layers_checked=len(view["layers"]),
                       layer_sizes=[len(l) for l in view["layers"]],frames=len(samples),fps=18,
                       sha256=digest(output),width=1120,height=650))


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for field in ("previous","candidate","evidence","output","receipt"):
        p.add_argument(field,type=lambda s:Path(s).resolve())
    render(**vars(p.parse_args()))
