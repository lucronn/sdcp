"""Enumerate every valid pair on the pictured board and several edge-case rooms."""
from hashlib import sha256
import json
from pathlib import Path
import sys


def neighbors(cell, walls):
    y,x=divmod(cell,30)
    return [ny*30+nx for ny,nx in ((y-1,x),(y+1,x),(y,x-1),(y,x+1))
            if 0<=nx<30 and 0<=ny and ny*30+nx<len(walls) and walls[ny*30+nx]==0]


def check(agent, cells):
    walls = tuple(2 if c==">" else int(c=="#") for c in cells)
    _, success = agent.flower_intercept_board(walls)
    open_cells = [i for i,wall in enumerate(walls) if not wall]
    near = {cell:neighbors(cell,walls) for cell in open_cells}
    pairs = trapped = 0
    for flower in open_cells:
        for dest in open_cells:
            if dest==flower:
                expected=1.0
            else:
                drifts=[n for n in near[flower] if n!=dest] or [flower]
                trapped+=drifts==[flower]
                expected=.93*sum(tile in near[dest] for tile in drifts)/len(drifts)
            assert success(dest,flower,2)==expected,(dest,flower,expected)
            assert success(dest,flower,1)==float(dest==flower)
            pairs+=1
    return dict(open_cells=len(open_cells),ordered_pairs=pairs,trapped=trapped)


if __name__=="__main__":
    role=sys.argv[1]
    runtime,official,picture=map(Path,sys.argv[2:])
    here=Path(__file__).resolve().parent
    ids=json.loads((here/"identity.json").read_bytes())
    assert sha256((runtime/"agent.py").read_bytes()).hexdigest()==ids[role+"_agent"]
    sys.path[:0]=[str(runtime),str(official)]
    import agent
    data=picture.read_bytes()
    cells,hud=agent.dungeon_scene(data)
    assert hud["floor"]==4 and hud["battery"]==10 and cells.count("@")==cells.count(">")==1
    rooms={"linux-frame-512":cells}
    for name,rows in {"isolated":[".#."],"single-exit":["..#."],
                      "corners":[".....",".#.#.","..>.."],"row-boundary":["#"*29+".","."]}.items():
        rooms[name]="".join(row.ljust(30,"#") for row in rows)
    print(json.dumps({name:check(agent,room) for name,room in rooms.items()},indent=2))
