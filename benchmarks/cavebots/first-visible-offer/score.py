"""Compare two real Cavebots runs from their pictures, input receipts, and organizer score rows."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
CASES = {"march": ("2032-03-04","cave-dig-march04-v1",30),
         "april": ("2032-04-07","cave-offer-april7-v1",90),
         "may": ("2032-05-11","cave-offer-may11-v1",90)}


def read(path):
    return json.loads(path.read_bytes())


def turn(row):
    return [row["tool"], row["params"]]


def score(folder, expected, case):
    from cave_practice import CAVE_RECIPES, CAVE_SITE, cave_number, cave_tooltip, read_scene
    import polars as pl

    run = read(folder/"practice.json")
    day, salt, seconds = CASES[case]
    assert (run["game"], run["practice_date"], run["practice_seed_salt"], run["game_s"]) == ("cavebots",day,salt,seconds)
    assert run["notebook_sha256"] == expected
    assert not any(run[k] for k in ("dropped","refused","agent_errors"))
    rows = list(map(json.loads,(folder/"turns.jsonl").read_text().splitlines()))
    by_frame = {r["frame"]:r for r in rows}
    assert list(by_frame) == list(range(4,seconds*20,4)) and len(rows)==run["steps"]==len(by_frame)
    for a,b in zip(rows,rows[1:]):
        receipt = b["previous"]
        assert receipt["ok"] and receipt["tool"]==a["tool"] and receipt["frame"]==b["frame"]
        assert not any(receipt.get(k) for k in ("error","notice","replaced","dropped"))
        assert a["frame"] < receipt["run_frame"] <= receipt["received_frame"] <= b["frame"]

    ledger=run["cave_builds"]
    assert sum(turn(r)==["press_key",{"key":"q"}] for r in rows) == ledger["q_presses"]
    assert [r["cave_build_spend"] for r in rows if "cave_build_spend" in r] == ledger["verified"]
    purchases=[]
    for paid in ledger["verified"]:
        f,end=paid["frame"],paid["observed_frame"]
        issued=by_frame[f]
        assert turn(issued)==["press_key",{"key":"q"}]
        assert by_frame[paid["applied_frame"]]["previous"]["tool"]=="press_key"
        photos=[]
        for tick,name in ((f,issued["cave_build_offer"]["image"]),(end,paid["image"])):
            original=(folder/name).read_bytes()
            key=sha256(original).hexdigest()
            assert key==by_frame[tick]["image_sha256"]
            scene,image,hud=read_scene(original,resource_first=False)
            assert scene=="battle"
            stone=cave_number(hud,749)
            if tick==f:
                pt=tuple(paid["point"])
                assert cave_tooltip(image,pt,(8,34),CAVE_SITE)=="site"
                assert cave_tooltip(image,pt,(64,56),CAVE_RECIPES)==paid["recipe"]
                assert [cave_number(hud,x) for x in (123,416,749)]==[paid[k] for k in ("energy","iron","stone")]
            else:
                assert stone==paid["stone_after"]==paid["stone"]-{"power":6,"smelter":5}[paid["recipe"]]
            photos.append(key)
        purchases.append({"requested_frame":f,"paid_frame":end,"point":paid["point"],"recipe":paid["recipe"],
                          "stone_before":paid["stone"],"stone_after":paid["stone_after"],"photos":photos})

    excavated=[r["dig_outcome"] for r in rows if r.get("dig_outcome",{}).get("outcome")=="excavated"]
    assert len(excavated)==run["cave_digs"]["excavated"]
    for outcome in excavated:
        assert (folder/outcome["image"]).is_file()
        issued=by_frame[outcome["click_frame"]]
        assert issued["tool"]=="click" and issued["dig_click"]["point"]==outcome["point"]
        assert outcome["pictures"][-1]["stone"]>outcome["pictures"][0]["stone"]
    battle=run["cave_survival"]["best_battle_hud_interval"]
    for bound in ("start","end"):
        photo=battle["images"][bound]
        assert sha256((folder/photo["image"]).read_bytes()).hexdigest()==photo["sha256"]==by_frame[battle[bound+"_frame"]]["image_sha256"]
    official,=pl.read_parquet(folder/"submission.parquet").to_dicts()
    assert official==run["gateway_row"]
    return rows, {"notebook":expected,"seed":run["seed"],"decisions":len(rows),"verified_prior_actions":len(rows)-1,
                  "purchases":purchases,"unconfirmed_q":ledger["q_presses"]-len(purchases),
                  "excavated":len(excavated),"battle_s":battle["duration_s"],"official":official["score"],"raw":run["raw_score"]}


def compare(parent,trial,source,case):
    sys.path.insert(0,str(source))
    selected=read(HERE.parent/"sampled-block-votes/dig-rows/nearby/package.json")["notebook"]
    candidate=read(HERE/"package.json")["notebook"]
    a,old=score(parent,selected,case)
    b,new=score(trial,candidate,case)
    assert old["seed"]==new["seed"]
    moves=next(((x,y) for x,y in zip(a,b,strict=True) if turn(x)!=turn(y)),None)
    picture=next((x["frame"] for x,y in zip(a,b,strict=True) if x["image_sha256"]!=y["image_sha256"]),None)
    change=None
    if moves:
        x,y=moves
        change={"frame":x["frame"],"common_picture":x["image_sha256"]==y["image_sha256"],
                "selected":turn(x),"trial":turn(y)}
    common = all(x["image_sha256"]==y["image_sha256"] for x,y in zip(a,b)
                 if not change or x["frame"]<=change["frame"])
    return {"map":case,"date":CASES[case][0],"salt":CASES[case][1],"selected":old,"trial":new,
            "first_changed_move":change,"first_changed_decision_picture":picture,"same_pictures_through_first_move":common}


if __name__ == "__main__":
    a,b,source=map(Path,sys.argv[1:4])
    print(json.dumps(compare(a,b,source,sys.argv[4]),indent=2))
