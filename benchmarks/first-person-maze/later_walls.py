"""Look up a wall photographed ahead in the later camera aimed directly at that side."""
from argparse import ArgumentParser
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import json
from pathlib import Path
import sys
from types import SimpleNamespace

import numpy as np

from distant_step import journal
from survey_review import command, photo


def notebook_source(directory, book):
    cells = {cell["id"]: "".join(cell["source"]) for cell in json.loads(book.read_bytes())["cells"]}
    for name in ("corridor", "agent"):
        assert cells[name] == f"%%writefile {name}.py\n" + (directory/(name+".py")).read_text()


def direct_depths(game, digest, floor):
    # Sample fresh columns from the native organizer image, independently of the participant's thumbnail.
    with photo(game,digest) as image:
        raw = np.asarray(image.crop((450,380,551,680)), dtype=np.int16)
    columns = raw[:,np.linspace(5,95,7).round().astype(int)]
    boundary = np.all(np.abs(columns[1:]-floor)<=17, axis=2)
    heights = np.where(boundary.any(axis=0), 1+boundary.argmax(axis=0), 300)
    return (300/heights).tolist()


def check(source, notebook, reader, future_book, game):
    notebook_source(source, notebook)
    notebook_source(reader, future_book)
    expected = json.loads(Path(__file__).with_name("remembered-build.json").read_bytes())["notebook"]
    assert sha256(future_book.read_bytes()).hexdigest() == expected
    spec = spec_from_file_location("wall_reader", reader/"corridor.py")
    new = module_from_spec(spec)
    spec.loader.exec_module(new)
    sys.path.insert(0,str(source))
    from agent import game_thumbnail
    from corridor import CorridorPlayer, photographed_depth

    packets, turns, _, _ = journal(game)
    run = json.loads((game/"practice.json").read_bytes())
    assert run["notebook_sha256"] == sha256(notebook.read_bytes()).hexdigest()
    engine = CorridorPlayer()
    explorer = engine.explorer
    forecasts, checks = {}, []
    for packet, turn in zip(packets, turns, strict=True):
        data = (game/"pictures"/(packet["image"]+".jpg")).read_bytes()
        assert sha256(data).hexdigest() == turn["image_sha256"]
        obs = SimpleNamespace(elapsed_s=packet["seconds"],info=packets[0]["info"],image=data,last_action=turn["previous"])
        direction = explorer.facing
        settled = explorer.active and explorer.phase=="explore" and obs.elapsed_s+1e-8 >= explorer.ready
        assert engine.decide(obs,game_thumbnail) == (turn["tool"],turn["params"])
        if not settled or not explorer.active:
            continue
        image = game_thumbnail(data,480)
        sight = photographed_depth(image,explorer.box,explorer.floor)
        point = explorer.point
        if (point,direction) in forecasts:
            direct = direct_depths(game,packet["image"],explorer.floor)
            cutoff = max(1.08,1.14*explorer.pitch)
            checks.append({"seen":forecasts[(point,direction)],"checked":obs.elapsed_s,"point":list(point),
                           "dir":direction,"actual_closed":sight["broad"]<=cutoff,"broad":sight["broad"],
                           "jpeg":packet["image"],"native_depths":direct,"native_near_columns":sum(d<=cutoff for d in direct)})
        move = command(turn)
        if not move or move[0]!="w" or not explorer.corridor_width:
            continue
        tangent = float(np.median([s for s in explorer.scales if s is not None]))
        view = new.photographed_depth(image,explorer.box,explorer.floor,keep_columns=True)
        offsets = new.pictured_side_walls(*view["columns"],tangent,explorer.pitch)
        dx,dy = explorer.directions[direction]
        for distance,side in offsets:
            ahead = point[0]+distance*dx,point[1]+distance*dy
            forecasts[(ahead,(direction+side)%4)] = {"t":obs.elapsed_s,"distance":distance,"jpeg":packet["image"]}
    return {"projected":len(forecasts),"later_checks":checks}


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for field in ("source","notebook","reader","future_book","game"):
        parser.add_argument(field,type=lambda x: Path(x).resolve())
    args=parser.parse_args()
    print(json.dumps(check(**vars(args)),indent=2))
