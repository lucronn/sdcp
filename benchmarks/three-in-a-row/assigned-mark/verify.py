"""Reconcile organizer clocks and the assigned mark against the photographed board and score."""
from argparse import ArgumentParser
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys

from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "continued-rounds"))
from counter_check import masks, difference
from score import read

LAYOUTS = read(HERE.parent / "continued-rounds/grid-agreement/layout-readings.json")
LINES = ((0,1,2),(3,4,5),(6,7,8),(0,3,6),(1,4,7),(2,5,8),(0,4,8),(2,4,6))
PICKERS = {960: (381,579,246), 440: (138,302,226)}


def winning(board, mark):
    return any(all(board[i] == mark for i in line) for line in LINES)


@lru_cache(maxsize=8096)
def camera(path, layout_name):
    assert sha256(path.read_bytes()).hexdigest() == path.stem
    geometry = LAYOUTS[layout_name]
    with Image.open(path) as photo:
        im = photo.convert("RGB")
    w, h = im.size
    assert list(im.size) == geometry["size"]
    if all(im.getpixel((x,h//2))[1] - im.getpixel((x,h//10))[1] > 14 for x in (2,w-3)):
        return "result", None
    xs, ys = geometry["board_x"], geometry["board_y"]
    # Compare interiors of all nine blue tiles. Their plain corners are clear of either mark.
    corners = [im.getpixel((x-31, y-31)) for y in ys for x in xs]
    plain=sum(max(abs(v-base) for v,base in zip(rgb,(31,53,64))) <= 12 for rgb in corners)
    # A winning line inverts its three tiles. Check the aligned fills and the dark
    # center of a cross (or the still-bright center of a ring) before counting it.
    highlights={}
    for i,(red,green,blue) in enumerate(corners):
        center=im.getpixel((xs[i%3],ys[i//3]))
        if green>140 and green-red>65 and center[1]<green-60:
            highlights[i]="X"
        elif red>155 and red-blue>85 and center[0]>red-40:
            highlights[i]="O"
    lit_line=(plain==6 and tuple(sorted(highlights)) in LINES and len(set(highlights.values()))==1)
    if plain < 8 and not lit_line:
        x, o, y = PICKERS[w]
        level = lambda col: im.getpixel((col+26,y))[1]
        left, right = level(x), level(o)
        selected = "X" if left > 135 and right < 82 else "O" if right > 135 and left < 82 else None
        return "other", selected
    board = []
    for y in ys:
        for x in xs:
            i=len(board)
            if lit_line and i in highlights:
                board.append(highlights[i])
                continue
            square = im.crop((x-43,y-43,x+44,y+44)).resize((24,24))
            pixels = square.get_flattened_data()
            cross = sum(g > 120 and b > 95 and g-r > 55 for r,g,b in pixels)
            ring = sum(r > 150 and g > 92 and r-b > 80 for r,g,b in pixels)
            board.append("X" if cross > 15 and ring < 5 else "O" if ring > 15 and cross < 5
                         else "." if max(cross,ring) < 6 else "?")
    return "board", "".join(board)


def episode(root, case, role, config, builds):
    folder = root / (case + "-" + role)
    layout = "wide" if case == "original" else case
    cfg = config[case]
    mark = "X" if case == "original" else "O"
    other = "O" if mark == "X" else "X"
    raw = read(folder / "gga_run_details.json")["per_game_results"][0]
    receipt = read(folder / "practice.json")
    packets = read(folder / "pictures.json")
    moves = [json.loads(l) for l in (folder / "turns.jsonl").read_bytes().splitlines()]
    due = cfg["seconds"]*20
    assert receipt["notebook_sha256"] == builds[role]["notebook"]
    assert receipt["practice_date"] == cfg["day"] and receipt["practice_seed_salt"] == cfg["salt"]
    assert raw["seed"] == receipt["seed"] and receipt["game_s"] == raw["elapsed_s"] == cfg["seconds"]
    assert raw["status"] == "ok" and raw["picture_stats"]["drawn"] == due
    assert len(packets) == len(moves) == raw["steps"] == raw["cadence_stats"]["replies"] == due//4-1
    assert not any(raw["cadence_stats"].get(k) for k in ("refused","dropped","replaced","reloads","relaunches"))
    assert not any((raw["action_errors"], raw["dropped"], raw["render_stats"]["input_timeouts"],
                    raw["render_stats"]["wall_capped_s"], receipt["agent_errors"]))
    info = packets[0]["info"]
    assert not {"game_id","title","genre"}.intersection(info)
    assert (info["description"],info["controls"],[info["width"],info["height"]]) == (cfg["goal"],cfg["controls"],cfg["size"])
    timeline = {}
    for j,(row,move) in enumerate(zip(packets,moves,strict=True)):
        frame = (j+1)*4
        assert row["frame"] == move["frame"] == frame and row["image"] == move["image_sha256"]
        assert [round(t*20) for t,_ in row["recent"]] == list(range(frame-3,frame+1))
        assert row["recent"][-1][1] == row["image"] and move["tool"] in ("click","skip")
        if j:
            ack = move["previous"]
            assert ack["ok"] is True and ack["tool"] == moves[j-1]["tool"]
            assert not any(ack.get(k) for k in ("error","dropped","replaced","notice"))
        for t,key in row["recent"]:
            kind, value = camera(folder/"pictures"/(key+".jpg"), layout)
            timeline[round(t*20)] = kind,value,key
    clicks = [m for m in moves if m["tool"] == "click"]
    assert len(moves)-len(clicks) == raw["cadence_stats"]["skipped"]
    panels, previous, last_board, terminal, zero = [], None, None, None, None
    for f,(kind,board,key) in timeline.items():
        if kind == "board" and "?" not in board:
            if zero is None:
                zero = key
            last_board = board
            if winning(board,mark) or winning(board,other) or "." not in board:
                terminal = board
        if kind == "result" and previous != "result":
            last_board = terminal or last_board
            terminal = None
            assert last_board is not None
            outcome = ("win" if winning(last_board,mark) else "loss" if winning(last_board,other)
                       else "draw" if "." not in last_board else "unresolved")
            panels.append(dict(frame=f, seconds=f/20, picture=key, board=last_board, outcome=outcome))
        if kind in ("result","board"):
            previous = kind
    if panels:
        geometry=LAYOUTS[layout]
        before=masks(folder/"pictures"/(zero+".jpg"), geometry)
        for panel in panels:
            after=masks(folder/"pictures"/(panel["picture"]+".jpg"),geometry)
            diffs=[difference(a,b) for a,b in zip(after,before,strict=True)]
            ordered=sorted(diffs,reverse=True)
            assert ordered[0] > .1 and ordered[0] > 2.5*ordered[1], (folder, panel, diffs)
            assert panel["outcome"] == ("win","draw","loss")[diffs.index(ordered[0])], (folder, panel,diffs)
            before=after
    start = next((m for m in clicks if timeline[m["frame"]][0]=="other" and m["params"]["y"]>.76*cfg["size"][1]),None)
    selected = timeline[start["frame"]][1] if start else None
    selector_click = None
    if start and mark == "O":
        _, ox, oy = PICKERS[cfg["size"][0]]
        selector_click = next((m["frame"] for m in clicks if m["frame"] < start["frame"]
                               and timeline[m["frame"]][:2] == ("other","X")
                               and abs(m["params"]["x"]-ox)<10 and abs(m["params"]["y"]-oy)<10),None)
    joined = []
    for m in clicks:
        f=m["frame"]; kind, board,_=timeline[f]
        if kind!="board":
            continue
        xs,ys=LAYOUTS[layout]["board_x"],LAYOUTS[layout]["board_y"]
        x,y=m["params"]["x"],m["params"]["y"]
        i=min(range(9), key=lambda n: (xs[n%3]-x)**2+(ys[n//3]-y)**2)
        assert abs(xs[i%3]-x)<10 and abs(ys[i//3]-y)<10 and board[i]=="."
        assert board.count("X")-board.count("O")==int(mark=="O") and not any(winning(board,k) for k in "XO")
        shown=next((t for t in range(f+1,min(due-3,f+16)) if timeline[t][0]=="board" and timeline[t][1][i]==mark),None)
        threats = [j for j,c in enumerate(board)
                   if c=="." and winning(board[:j]+other+board[j+1:],other)]
        joined.append(dict(frame=f,cell=i+1,board_before=board,acknowledged_picture_frame=shown,
                           blocked_immediate_win=(threats == [i] and shown is not None)))
    after=0 if not panels else sum(m["frame"] >= panels[-1]["frame"] for m in clicks)
    opening = next((f for f,(k,v,_) in timeline.items() if k=="board" and v.count("X")==1 and v.count(".")==8),None)
    wins=sum(p["outcome"]=="win" for p in panels)
    draws=sum(p["outcome"]=="draw" for p in panels)
    return dict(seed=raw["seed"],decisions=len(moves),frames=due,clicks=len(clicks),mark=mark,
                initial_selector=timeline[4][1],selector_click=selector_click,selected_at_start=selected,first_cpu_x=opening if mark=="O" else None,
                placements=joined,confirmed_placements=sum(p["acknowledged_picture_frame"] is not None for p in joined),
                wins=wins,draws=draws,losses=len(panels)-wins-draws,rounds=len(panels),results=panels,
                clicks_after_last_result=after)


def report(root, registry=HERE/"cases.json"):
    cfg,builds=read(registry),read(HERE/"builds.json")
    cases={case+"-"+role:episode(root,case,role,cfg,builds) for case in cfg for role in ("release","trial")}
    pair={}
    for case in cfg:
        a,b=cases[case+"-release"],cases[case+"-trial"]
        assert a["seed"]==b["seed"]
        if case=="original":
            def history(role):
                lines=(root/(case+"-"+role)/"turns.jsonl").read_bytes().splitlines()
                return [(r["frame"],r["tool"],r["params"],r["image_sha256"]) for r in map(json.loads,lines)]
            matches=sum(x==y for x,y in zip(history("release"),history("trial"),strict=True))
            pair[case]=dict(matching_controls_and_pictures=matches,passed=matches==149 and b["rounds"]==1 and a["results"]==b["results"])
        else:
            single=case=="wide"
            passed=(b["initial_selector"]=="X" and b["selector_click"] is not None and b["selected_at_start"]=="O"
                    and b["confirmed_placements"]>0 and b["first_cpu_x"] is not None
                    and b["selector_click"]<b["first_cpu_x"]<=b["placements"][0]["frame"]
                    and b["rounds"]>a["rounds"] and b["losses"]==0
                    and (b["rounds"]==1 and b["clicks_after_last_result"]==0 if single else b["rounds"]>=2))
            pair[case]=dict(passed=passed)
    return dict(cases=cases,pairs=pair,passed=all(r["passed"] for r in pair.values()))


if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    parser.add_argument("root",type=Path)
    parser.add_argument("--registry",type=Path,default=HERE/"cases.json")
    args=parser.parse_args()
    print(json.dumps(report(args.root,args.registry),indent=2))
