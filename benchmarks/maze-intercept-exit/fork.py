"""Reconstruct the recorded intercept and both possible post-pickup exits from original game pictures."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0,str(ROOT / "maze-flower-rescue"))
from check import ARROWS, accepted, moves, read_picture, stationary_route


def analyze():
    source = ROOT / "maze-flower-approach/mac-july"
    doc = json.loads(gzip.decompress((source/"run.json.gz").read_bytes()))
    ids = json.loads((ROOT/"maze-flower-approach/identity.json").read_bytes())
    assert doc["served"] == doc["practice"]["notebook_sha256"] == ids["candidate"]
    rows = {row["frame"]:row for row in doc["turns"]}
    photos = {}
    def observe(f):
        row = rows[f]
        name = row["image_sha256"] + ".jpg"
        path = next(p for p in (source/"pictures"/name, HERE/"pictures"/name) if p.is_file())
        assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
        cells,hud = read_picture(path)
        assert (cells,hud) == (row["maze_tiles"],row["hud"])
        photos[str(f)] = row["image_sha256"]
        return cells,hud
    board,hud = observe(7384)
    step, charged = observe(7392),observe(7400)
    end, entry = observe(7456)
    origin, stairs = board.index("@"),board.index(">")
    assert all(accepted(rows[f],rows[f-4]) for f in range(7388,7460,4))
    assert rows[7384]["params"]["key"] == "ArrowDown" and rows[7392]["params"]["key"] == "ArrowRight"
    assert step[0].index("@") == charged[0].index("@") and step[0][step[0].index("@")+1] == "f"
    reward = charged[1]["battery"]-step[1]["battery"]
    assert charged[1]["nutrients"]==step[1]["nutrients"]+1 and entry["floor"]==hud["floor"]+1
    old = [r.get("hud") for r in rows.values() if r["frame"] < 7384]
    awards = Counter(b["battery"]-a["battery"] for a,b in zip(old,old[1:])
                     if a and b and a["floor"]==b["floor"] and b["nutrients"]==a["nutrients"]+1 and 0<a["battery"]<=35)
    assert set(awards)=={reward}
    def adjacent(cell):
        return [dest for delta in ARROWS.values() if 0<=(dest:=cell+delta)<600 and abs(dest%30-cell%30)<=1]
    def open_neighbors(cell):
        return [c for c in adjacent(cell) if board[c]!="#" and c!=stairs]
    def options(cell):
        return open_neighbors(cell) + ([cell] if any(board[c]=="#" for c in adjacent(cell)) else [])
    @lru_cache(None)
    def score(cell, flower, remaining):
        if cell==flower:return 1.
        if remaining==1:return 0.
        next_flower=[c for c in open_neighbors(flower) if c!=cell] or [flower]
        def best(f):
            if f in open_neighbors(cell):return 1.
            return max(score(dest,f,remaining-1) for dest in options(cell))
        return .93*sum(best(f) for f in next_flower)/len(next_flower)
    flowers = [i for i,c in enumerate(board) if c=="f"]
    ground = board.replace("f",".").replace("@",".")
    best = max(moves(board.replace("f","."),hud["battery"]).values())
    assert best<=0
    choices={}
    for arrow,offset in ARROWS.items():
        dest=origin+offset
        if dest not in open_neighbors(origin) or board[dest]!=".":continue
        probabilities=[score(dest,f,hud["battery"]) for f in flowers]
        highest=max(probabilities)
        target=flowers[probabilities.index(highest)]
        shared=sorted(set(open_neighbors(dest))&set(open_neighbors(target)))
        after=hud["battery"]-1+reward
        placed=ground[:dest]+"@"+ground[dest+1:]
        exits=moves(placed,after)
        key=max(exits,key=exits.get)
        route=stationary_route(placed,after,key)
        assert route and route[-1][1]==stairs and route[-1][2]==exits[key]
        choices[arrow]=dict(destination=dest,flower=target,chance=round(highest,8),next_pickups=shared,
                            conditional_exit_charge=exits[key],conditional_walk=[p for _,p,_ in route])
    down,right=choices["ArrowDown"],choices["ArrowRight"]
    assert down["chance"]==right["chance"]==max(c["chance"] for c in choices.values())
    assert down["next_pickups"]==right["next_pickups"]==[step[0].index("@")+1]
    assert down["conditional_exit_charge"]==entry["battery"]<right["conditional_exit_charge"]
    return dict(parent=doc["served"],frame=7384,player=origin,charge=hud["battery"],prior_positive_exit=best,
                earlier_uncapped_awards=dict(awards),choices=choices,originals=photos,
                actual_catch_cell=step[0].index("@"),actual_next_floor=entry["floor"],actual_entry_charge=entry["battery"])


if __name__ == "__main__":
    print(json.dumps(analyze(),indent=2))
