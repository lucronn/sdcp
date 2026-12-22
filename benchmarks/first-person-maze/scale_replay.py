"""Remeasure the same stationary maze photographs at three resolutions."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys

from survey_review import command


def measure(source, notebook, recording):
    build = json.loads(Path(__file__).with_name("optics-build.json").read_bytes())
    assert sha256(notebook.read_bytes()).hexdigest() == build["notebook"]
    cells = {c["id"]: "".join(c["source"]) for c in json.loads(notebook.read_bytes())["cells"]}
    for name in ("agent","corridor"):
        assert cells[name] == f"%%writefile {name}.py\n" + (source/(name+".py")).read_text()
    sys.path.insert(0,str(source))
    from agent import game_thumbnail
    from corridor import floor_color, optical_scale, photographed_depth, pictured_width, scene_bounds, side_spacing
    turns = [json.loads(line) for line in (recording/"turns.jsonl").read_bytes().splitlines()]
    pictures = json.loads((recording/"pictures.json").read_bytes())
    raw = []
    for turn,packet in zip(turns,pictures,strict=True):
        move = command(turn)
        if move == ("ArrowRight",3):
            jpg = (recording/"pictures"/(packet["image"]+".jpg")).read_bytes()
            assert sha256(jpg).hexdigest() == turn["image_sha256"] == packet["image"]
            raw.append((packet["seconds"],jpg))
        elif turn["tool"] != "skip":
            break
    # The original referee independently established 12 three-frame holds per rotation.
    assert len(raw) >= 12
    result = {}
    for width in (480,720,1000):
        box = floor = spacing = opening = None
        measured = []
        for seconds,jpeg in raw[:12]:
            im = game_thumbnail(jpeg,width)
            if not box:
                box = scene_bounds(im)
                floor = floor_color(im,box)
            frame = photographed_depth(im,box,floor,measure_planes=True)
            if not measured:
                spacing = side_spacing(frame["planes"])
                opening = frame["pitch"]
            measured.append({"seconds":seconds,"optical_scale":optical_scale(frame["planes"])})
        result[str(width)] = {"opening_jump":opening,"usable_views":[r for r in measured if r["optical_scale"]],
                              "projected_corridor_width":pictured_width(spacing,[r["optical_scale"] for r in measured])}
    return result


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    for name in ("source","notebook","recording"):
        cli.add_argument(name,type=lambda value: Path(value).resolve())
    args=cli.parse_args()
    print(json.dumps(measure(args.source,args.notebook,args.recording),indent=2))
