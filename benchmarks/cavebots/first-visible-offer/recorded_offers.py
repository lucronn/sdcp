"""Find early offers on the selected player's original two ten-minute trajectories."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"sampled-block-votes"))
from benchmark import installed, new_player
from build_read_diagnostic import pictures


def trace(folder, current, candidate):
    player = new_player(current)
    practice = json.loads((folder/"practice.json").read_bytes())
    assert practice["steps"]==2999 and practice["game_s"]==600
    old_requests={}
    paid={p["frame"]:p for p in practice["cave_builds"]["verified"]}
    observations=[]
    moves=0
    for obs,recorded in pictures(folder):
        order=player.cave.order
        if order and order.action=="inspect site" and order.frame==obs.frame-obs.info["grid_frames"]:
            row={"hover_frame":order.frame,"frame":obs.frame,"point":list(order.point),"hover":list(order.hover or order.point)}
            proposed=candidate.CaveManager()
            if proposed.first_site_offer(obs,order):
                row.update(recipe=proposed.order.tile,stone=proposed.order.stone)
            observations.append(row)
            old_requests[order.frame]=row
        move=player.step(obs,[])
        assert (move.tool,move.params)==recorded
        moves+=1
        if (order and order.action=="inspect site" and order.frame in old_requests
                and (move.tool,move.params)==("press_key",{"key":"q"})):
            row=old_requests[order.frame]
            row["later_q_frame"]=obs.frame
            if obs.frame in paid:
                payment=paid[obs.frame]
                assert payment["point"]==row["hover"]
                row.update(paid_frame=payment["observed_frame"],paid_recipe=payment["recipe"])
    assert moves==practice["steps"]
    early=[r for r in observations if "recipe" in r]
    matched=[r for r in early if r.get("paid_recipe")==r["recipe"]]
    return {"controls":moves,"site_hovers":len(observations),"early_offers":len(early),
            "later_paid_for_same_recipe":len(matched),"original_paid_purchases":len(paid),
            "earlier_decision_frames":[r["later_q_frame"]-r["frame"] for r in matched],
            "offers":observations}


if __name__=="__main__":
    selected,trial,kit,august,november=map(Path,sys.argv[1:])
    sys.path[:0]=[str(selected),str(kit)]
    for folder,pin in ((selected,HERE.parent/"sampled-block-votes/dig-rows/nearby/package.json"),(trial,HERE/"package.json")):
        assert sha256((folder.parent/"sdcp-contest.ipynb").read_bytes()).hexdigest()==json.loads(pin.read_bytes())["notebook"]
    current=installed(selected,"history_selected")
    candidate=installed(trial,"history_candidate")
    print(json.dumps({p:trace(folder,current,candidate) for p,folder in (("august",august),("november",november))},indent=2))
