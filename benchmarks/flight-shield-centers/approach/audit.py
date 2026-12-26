"""Re-read the flight HUD, original camera and input receipts from one registered game."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
from itertools import groupby
import json
from math import dist
from pathlib import Path
import sys

from flight_pair import GAME, HERE, SALTS, SECONDS, read
from shield_camera import inspect, pickups, appearances
from position import axis, evaluate as position_errors


def approach_errors(observations, packets, turns):
    import numpy as np
    frames={r["frame"]:r for r in observations}
    eligible=0
    rows=[]
    for packet, turn in zip(packets, turns, strict=True):
        f=turn["frame"]
        a, b, c=(frames.get(f+k) for k in (-4,0,4))
        if not a or not b or not a["ship"] or not b["ship"] or dist(a["ship"],b["ship"])>15:
            continue
        targets=set(map(tuple,a["marks"])) & set(map(tuple,b["marks"]))
        if not any(dist(b["ship"],p)<=24 for p in targets):
            continue
        ack=turn["previous"] or {}
        keys=packet["held"].get("keys")
        if (keys is None or not set(keys)<=set("wasd") or {"w","s"}<=set(keys) or {"a","d"}<=set(keys)
                or not ack.get("ok") or ack.get("tool")!="sequence" or not f-4<ack.get("run_frame",-1)<=f
                or any(ack.get(k) for k in ("dropped","replaced","error","notice"))):
            continue
        eligible+=1
        if c and c["ship"]:
            rows.append((np.subtract(b["ship"],a["ship"]),axis(keys),np.subtract(c["ship"],b["ship"])))
    calibration=read(HERE/"positions.json")
    return dict(eligible=eligible,unreadable_next=eligible-len(rows),
                errors=position_errors(np.asarray(rows),calibration["drift_factor"],
                                       calibration["normalized_key_speed"]) if rows else None)


def save(path,record):
    path.write_text(json.dumps(record,indent=2)+"\n")


def receipts(rows):
    return sum(
        bool((r:=current["previous"]) and r.get("ok") and r.get("tool")==last["tool"] and
             last["frame"]<r["run_frame"]<=r["received_frame"]<=current["frame"] and
             not any(r.get(k) for k in ("error","dropped","replaced","notice")))
        for last,current in zip(rows,rows[1:])
    )


def reserve_transitions(readings, money):
    transitions=[]
    final=None
    for leg in money["legs"]:
        segment=[r for r in readings if leg["first_s"]<=r["seconds"]<=leg["last_s"]]
        previous=None
        for reserve, group in groupby(segment,key=lambda r:r.get("ships")):
            span=list(group)
            if reserve is None or len(span)<2:
                continue
            if previous is not None and reserve<previous:
                transitions.append(dict(frame=span[0]["frame"],before=previous,after=reserve))
            previous=reserve
        if previous and leg["reliable"] and leg["result_cash"] is not None:
            card=next(r for r in readings if r["seconds"]>leg["last_s"] and r.get("menu") and
                      r.get("result_cash")==leg["result_cash"])
            transitions.append(dict(frame=card["frame"],before=previous,after=0,confirmed_result_card=True))
            previous=0
        final=previous
    return final,transitions


def score(live,case,role,kit,source,out):
    sys.path[:0]=[str(kit),str(source)]
    import polars as pl
    from practice_hud import confirmed_flight_earnings, pictured_panel, read_panel, read_flight_menu
    game=live/f"{case}-{role}"
    practice=read(game/"practice.json")
    official,=read(game/"gga_run_details.json")["per_game_results"]
    saved,=pl.read_parquet(game/"submission.parquet").to_dicts()
    if saved!=practice["gateway_row"] or saved["game_id"]!=GAME or saved["score"]!=official["normalized_score"]:
        raise ValueError("Organizer outputs disagree")
    expected_id=(read(HERE/"package.json") if role=="trial" else read(HERE/"release.json"))["notebook"]
    if (practice["notebook_sha256"]!=expected_id or read(game/"notebook/listening.json")["notebook_sha256"]!=expected_id
            or official["seed"]!=practice["seed"] or practice["practice_seed_salt"]!=SALTS[case]):
        raise ValueError("Unexpected notebook or game")
    packets=read(game/"pictures.json")
    rows=[json.loads(l) for l in (game/"turns.jsonl").read_text().splitlines()]
    if not rows or len(packets)!=len(rows) or official["steps"]!=len(rows) or practice["steps"]!=len(rows):
        raise ValueError("Missing game record")
    frames=[]; seen=set(); readings=[]
    for packet,turn in zip(packets,rows,strict=True):
        tick=turn["frame"]
        if packet["frame"]!=tick or packet["image"]!=turn["image_sha256"] or packet["recent"][-1]!=[tick/20,packet["image"]]:
            raise ValueError("Camera and controls disagree")
        for time,key in packet["recent"]:
            frame=round(time*20)
            if abs(time-frame/20)>.000001:
                raise ValueError("Picture escaped the organizer clock")
            frames.append(frame)
            if key not in seen:
                if sha256((game/"pictures"/(key+".jpg")).read_bytes()).hexdigest()!=key:
                    raise ValueError(f"Camera hash differs at {frame}")
                seen.add(key)
        raw=(game/"pictures"/(packet["image"]+".jpg")).read_bytes()
        hud=read_panel(pictured_panel(raw)) or read_flight_menu(raw)
        for field in ("cash","ships","menu","result_cash","cash_candidates","cash_prefix_candidates"):
            if hud.get(field)!=turn.get(field):
                raise ValueError(f"Pictured {field} differs at {tick}")
        readings.append(dict(turn,**{k:v for k,v in hud.items()}))
    closing=[(t,(game/"pictures"/(key+".jpg")).read_bytes()) for t,key in packets[-1]["recent"][-2:]]
    clean_receipts=receipts(rows)
    cadence=official["cadence_stats"]
    clean=(frames==list(range(1,SECONDS*20-3)) and [r["frame"] for r in rows]==list(range(4,SECONDS*20,4))
           and clean_receipts==len(rows)-1 and official["status"]=="ok" and official["elapsed_s"]==practice["game_s"]==SECONDS
           and cadence["replies"]==len(rows) and official["picture_stats"]["drawn"]==SECONDS*20
           and not any(cadence[k] for k in ("dropped","refused","replaced","reloads","relaunches"))
           and not any(practice[k] for k in ("wall_capped_s","agent_errors","refused","dropped")) and not official["action_errors"])
    money=confirmed_flight_earnings(readings,closing_frames=closing if clean else ())
    if money!=practice["flight_earnings"]:
        raise ValueError("Reconstructed flight balance does not match score receipt")
    best=max((leg["result_cash"] if leg["result_cash"] is not None else leg["confirmed_peak"]
              for leg in money["legs"] if leg["reliable"]),default=None)
    final_ships,transitions=reserve_transitions(readings,money)
    observations=inspect(game,packets)
    accepted=pickups(observations)
    output=dict(case=case,role=role,notebook=expected_id,seed=official["seed"],turns=len(rows),camera_frames=len(frames),
                clean_clock=clean,clean_receipts=clean_receipts,best_cash=best,confirmed_cash=money["confirmed_dollars"],
                final_ships=final_ships,confirmed_restarts=money["confirmed_restarts"],
                reserve_losses=sum(t["before"]-t["after"] for t in transitions),
                transitions=transitions,raw_score=official["score"],organizer_row=saved,confirmed_shields=accepted,
                appearances=appearances(observations,accepted),near_shield_positions=approach_errors(observations,packets,rows))
    out.mkdir(exist_ok=True,parents=True)
    with gzip.open(out/"frames.json.gz","wt") as dest:
        json.dump(observations,dest,separators=(",",":"))
    save(out/"result.json",output)
    print(role,case,best,final_ships,output["reserve_losses"],[e["seconds"] for e in accepted],clean,flush=True)
    return output


def compare(live,case,out):
    arms=[live/f"{case}-{r}" for r in ("selected","trial")]
    turns=[[json.loads(l) for l in (g/"turns.jsonl").read_text().splitlines()] for g in arms]
    cams=[read(g/"pictures.json") for g in arms]
    maps=[{round(t*20):key for p in cam for t,key in p["recent"]} for cam in cams]
    first_picture=next((frame for frame in sorted(set(maps[0])|set(maps[1])) if maps[0].get(frame)!=maps[1].get(frame)),None)
    first=None; before_keys=None; after_keys=None; same_other=None
    for a,b in zip(*turns):
        if (a["frame"],a["tool"],a["params"])!=(b["frame"],b["tool"],b["params"]):
            first=a["frame"]
            a_steps=a["params"].get("steps",[]); b_steps=b["params"].get("steps",[])
            before_keys=[s.get("keys") for s in a_steps];after_keys=[s.get("keys") for s in b_steps]
            same_other=bool(a_steps and b_steps and a["frame"]==b["frame"] and a["tool"]==b["tool"] and
                            [{k:v for k,v in s.items() if k!="keys"} for s in a_steps]==[{k:v for k,v in s.items() if k!="keys"} for s in b_steps])
            break
    a,b=[read(out/f"{case}-{role}"/"result.json") for role in ("selected","trial")]
    common=(a["seed"]==b["seed"] and maps[0].get(1)==maps[1].get(1) and
            (first_picture is None or (first is not None and first_picture>first)))
    paired=dict(case=case,selected=a,trial=b,first_changed_request=first,first_changed_picture=first_picture,
                same_camera_to_first_change=common,previous_keys=before_keys,new_keys=after_keys,
                other_request_fields_match=same_other,comparable=bool(common and a["clean_clock"] and b["clean_clock"] and (first is None or same_other)))
    save(out/(case+".json"),paired)
    return paired


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("live","kit","source","output"):
        p.add_argument(name,type=lambda s:Path(s).resolve())
    p.add_argument("case",choices=SALTS)
    p.add_argument("--role",choices=("selected","trial"))
    a=p.parse_args()
    for role in ((a.role,) if a.role else ("selected","trial")):
        score(a.live,a.case,role,a.kit,a.source,a.output/f"{a.case}-{role}")
    if not a.role:
        compare(a.live,a.case,a.output)
