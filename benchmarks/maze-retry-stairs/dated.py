"""Verify the registered first staircase and the final scores in the full dated pairs."""
import json
from pathlib import Path
import sys

from live import crossings, game

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"maze-next-floor"))
from compare import action, read_game


def check(name, root):
    date={"april":"2026-04-17","july":"2026-07-23","september":"2026-09-16"}[name]
    ids=json.loads((HERE/"identity.json").read_bytes())
    case=json.loads((HERE/"opportunities.json").read_bytes())[name]["verified"][0]
    historical_folder = (HERE.parent/"maze-flower-response/july-control" if name=="july"
                         else HERE.parent/"maze-next-floor"/(name+"-control-repeat"))
    historical=game(historical_folder)
    source=next(r for r in historical["turns"] if r["frame"]==case["frame"])
    steps=(case["first"],case["second"])
    sides={}
    ledgers={}
    for role in ("selected","candidate"):
        folder=root/(name+"-"+role)
        summary,turns=read_game(folder,date,ids[role],ids[role+"_agent"])
        assert summary["seed"]==historical["practice"]["seed"]
        rows={r["frame"]:r for r in turns}
        passages=crossings(folder,rows,source["maze_tiles"],source["hud"],*steps)
        exact_candidates=[r["frame"] for r in turns if r.get("maze_tiles")==source["maze_tiles"] and
                          r.get("hud")==source["hud"] and r["tool"]=="press_key" and r["params"].get("key")==steps[0]]
        assert passages and passages[0]["start"]==min(exact_candidates)
        coverage={str(f):sum((folder/"pictures"/(rows[i]["image_sha256"]+".jpg")).is_file()
                             for i in range(f,f+25,4) if i in rows) for f in exact_candidates}
        sides[role]=dict(steps=summary["steps"],missing=sorted(set(range(4,12000,4))-rows.keys()),
                         clean=summary["clean"],bad_receipts=summary["bad_receipts"],errors=summary["errors"],
                         original_pictures_in_seven_turn_window=coverage,peak=max(summary["attempts"],key=lambda a:a["peak"]),crossings=passages)
        ledgers[role]=rows
    selected,trial=(sides[x]["crossings"][0] for x in ("selected","candidate"))
    assert (selected["floor_to"],selected["charge"],selected["food"])==(trial["floor_to"],trial["charge"],trial["food"])
    old,new=ledgers.values()
    prefix=0
    first_gap=None
    for frame in range(4,12000,4):
        a,b=old.get(frame),new.get(frame)
        if a is None or b is None:
            first_gap=dict(frame=frame,selected_received=a is not None,candidate_received=b is not None)
        elif a["image_sha256"]!=b["image_sha256"] or action(a)!=action(b):
            first_gap=dict(frame=frame,same_picture=a["image_sha256"]==b["image_sha256"],selected=action(a),candidate=action(b))
        if first_gap:break
        prefix+=1
    return dict(date=date,registered_frame=case["frame"],opening_board_and_counters_match=True,
                identical_starting_jpeg=selected["pictures"][0]["picture"]==trial["pictures"][0]["picture"],
                same_arrival_board=old[selected["arrival"]]["maze_tiles"]==new[trial["arrival"]]["maze_tiles"],
                same_arrival_hud=old[selected["arrival"]]["hud"]==new[trial["arrival"]]["hud"],
                duration_saved_s=(selected["duration_frames"]-trial["duration_frames"])/20,
                candidate_arrival_earlier_by_s=(selected["arrival"]-trial["arrival"])/20,
                identical_starting_turns=prefix,first_difference=first_gap,participants=sides)


if __name__=="__main__":
    print(json.dumps(check(sys.argv[1],Path(sys.argv[2]) if len(sys.argv)>2 else HERE/"full"),indent=2))
