"""Check the original board-count target and the later registered win target separately."""
from hashlib import sha256
import json
from pathlib import Path
import sys
from faint_courses import BASE,HERE


def read(root,name):
    return json.loads((root/name).read_bytes())


def frozen_controls():
    selected=read(BASE,"package.json")["notebook"]
    new=read(HERE,"package.json")["notebook"]
    public=read(HERE,"public-starters.json")
    records=(HERE/"public-controls.jsonl").read_bytes()
    assert sha256(records).hexdigest()==public["controls_sha256"]
    turns=[json.loads(l) for l in records.splitlines()]
    assert (public["selected"],public["revised"])==(selected,new)
    assert len(turns)==596 and len({t["request"] for t in turns})==596
    assert all(t["selected"]==t["revised"] for t in turns) and public["first_difference"] is None
    assert all(card["verified_requests"]==card["matching_controls"]==149 for card in public["games"].values())
    for case in ("landscape","portrait"):
        card=read(HERE,"square-"+case+".json")
        assert card["notebook"]==new and card["status"]=="matched" and card["verified_requests"]==card["matching_controls"]==149
    return selected,new


def report(folder,win_target=False):
    selected,new=frozen_controls()
    cases=("oblong","compact") if win_target else ("wide","square")
    result={"candidate":new,"selected_at_freeze":selected,"endpoint":"terminal wins" if win_target else "board-to-board advances",
            "public_controls_preserved":596,"square_controls_preserved":298,"hosts":{}}
    qualified=True
    for host in ("mac","ubuntu"):
        records=read(folder,host+"-results.json")
        finishes=read(folder,host+"-finishes.json")
        delta=0
        held=True
        table={}
        for case in cases:
            first,second=(records[r+"-"+case] for r in ("selected","revised"))
            assert first["first_image"]==second["first_image"] and first["seed"]==second["seed"]
            values=[]
            for role,pin,card in (("selected",selected,first),("revised",new,second)):
                name=role+"-"+case
                finish=finishes[name]
                assert card["notebook"]==pin and card["case"]==case and card["seconds"]==30
                assert finish["final_image"]==card["last_image"] and finish["final_frame"]==card["last_frame"]
                assert len(card["checks"])==card["actions"].get("click",0)
                count=card["outcomes"].get("confirmed advance",0)
                terminal=finish["win"]
                if terminal:
                    event,=[c for c in card["checks"] if c.get("post_image")==finish["final_image"] and c["outcome"]=="changed final level without a board"]
                    assert event["frame"]==finish["winning_decision_frame"] and event["applied_frame"]==finish["winning_receipt_frame"]
                    assert event["post_frame"]/20==finish["win_visible_s"] and event["frame"]<event["applied_frame"]<=event["post_frame"]
                    assert finish["number_correlation"]>=.90 and min(finish["ink_overlap"].values())>=.84
                elif terminal is False:
                    assert finish["board_visible"]
                lives=finish["three_hearts_throughout"] and set(card["hearts_per_unique_picture"])=={"3"}
                held=held and lives and terminal is not None
                values.append(int(terminal is True) if win_target else count)
                table[name]={"boards":count,"win":terminal,"all_three_hearts":lives,"win_visible_s":finish["win_visible_s"],
                             "decisions":card["decisions"],"missed_ticks":card["missed_ticks"]}
            held=held and values[1]>=values[0]
            delta+=values[1]-values[0]
        result["hosts"][host]={"games":table,"gain":delta,"met":bool(held and delta>=1)}
        qualified=qualified and result["hosts"][host]["met"]
    result["meets_registered_selection"]=bool(qualified)
    return result


if __name__=="__main__":
    wins=sys.argv[1:]==["--win-check"]
    print(json.dumps(report(HERE/"win-check" if wins else HERE,wins),indent=2))
