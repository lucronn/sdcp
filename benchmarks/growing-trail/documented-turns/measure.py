"""Score original organizer cameras and compare physical and logical turns across keyboard layouts."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from runpy import run_path
import sys
import tarfile

from play import DIRECTIONS, FIELD, HERE, LAYOUTS, ORIGINAL, PARENT, SALTS, SEEDS, TRAIL, read, save

score_game = run_path(str(TRAIL/"measure_trail.py"))["measure_run"]
sys.path.insert(0,str(TRAIL))
from turns import measure as photographed_turns

def original_files(path):
    with tarfile.open(path,"r:gz") as archive:
        return {m.name:archive.extractfile(m).read() for m in archive if m.isfile()}

def game(path, seed, layout, role):
    files = original_files(path)
    fixture = json.loads(files["fixture.json"])
    source = read(TRAIL/"protocol.json")
    date, size = SEEDS[seed]
    keys, brief = LAYOUTS[layout]
    expected = read((PARENT if role=="selected" else HERE)/"release.json")["notebook"]
    assert fixture["keys"]==list(keys) and fixture["original"]==source["asset_sha256"] and fixture["size"]==size
    assert fixture["served"]==read(HERE/"fixtures.json")[layout]["sha256"]
    listener = json.loads(files["notebook/listening.json"])
    assert listener["notebook_sha256"] == expected
    native, = json.loads(files["gga_run_details.json"])["per_game_results"]
    assert not (native["action_errors"] or native["dropped"])
    registry=json.loads(files["games.json"])["games"][FIELD]
    assert registry["published"] is False and registry["controls"]==fixture["controls"]==brief
    run=json.loads(files["practice.json"])
    assert run["practice_seed_salt"]==SALTS[seed]
    sc=score_game(files,expected,FIELD,size,date,30,source["description"],brief,False)
    rows=[json.loads(line) for line in files["turns.jsonl"].splitlines()]
    packets=json.loads(files["pictures.json"])
    timeline={round(seconds*20):digest for p in packets for seconds,digest in p["recent"]}
    inputs={}
    unconfirmed={"press_key":[], "sequence":[]}
    key_counts=Counter()
    for i,row in enumerate(rows):
        action,params=row["tool"],row["params"]
        if action=="press_key":
            key=params["key"]
            key_counts[key]+=1
            if key in keys:
                logical=DIRECTIONS[keys.index(key)]
            else:
                logical="unassigned "+key
            inputs[row["frame"]]=[action,logical]
        else:
            inputs[row["frame"]]=[action,params]
        if action in unconfirmed:
            next_receipt=rows[i+1]["previous"] if i+1<len(rows) else {}
            if not (next_receipt.get("tool")==action and next_receipt.get("ok") and
                    not any(next_receipt.get(k) for k in ("error","dropped","replaced","notice")) and
                    row["frame"]<next_receipt.get("run_frame",-1)<=next_receipt.get("received_frame",-1)<=rows[i+1]["frame"]):
                unconfirmed[action].append(row["frame"])
    # The last emitted key has no subsequent observation if it occurs on the final turn.
    missing=sorted(set(range(4,600,4))-inputs.keys())
    summary={k:sc[k] for k in ("notebook","seed","scheduled","turns","pictures","pickups","maximum_body",
                               "pictured_resets","events","resets","actions","gateway_round_trip_ms")}
    turned=photographed_turns(files,key_to_arrow=dict(zip(keys,ORIGINAL,strict=True)))
    by_frame={row["frame"]:row for row in rows}
    for event in turned["examples"]:
        event["physical_key"]=by_frame[event["frame"]]["params"]["key"]
    summary.update(physical_presses=dict(sorted(key_counts.items())), missing_frames=missing,
                   missing_press_receipts=unconfirmed["press_key"],missing_sequence_receipts=unconfirmed["sequence"],
                   seen_turns=turned,opening=timeline[min(timeline)],fixture=fixture["served"])
    return summary,inputs,{p["frame"]:p["image"] for p in packets},timeline

def matching(reference, actual):
    mismatches=[k for k in sorted(reference.keys()|actual.keys()) if reference.get(k)!=actual.get(k)]
    first=mismatches[0] if mismatches else None
    return dict(matching=len(reference.keys()|actual.keys())-len(mismatches), total=len(reference.keys()|actual.keys()),
                first_difference=None if first is None else dict(frame=first,reference=reference.get(first),actual=actual.get(first)))

def measure(folder,seeds):
    result={}
    for seed in seeds:
        games={}
        for layout in LAYOUTS:
            for role in ("selected","candidate"):
                name=layout+"-"+role
                games[name]=game(folder/(seed+"-"+name+".tar.gz"),seed,layout,role)
        arrow, *reference = games["arrows-selected"]
        data = {}
        for name, (sc, inputs, decision_images, frames) in games.items():
            assert sc["seed"]==arrow["seed"] and sc["opening"]==arrow["opening"]
            sc["against_selected_arrows"] = {label:matching(old,new) for label,old,new in zip(
                ("logical_turns","decision_pictures","camera_frames"),reference,(inputs,decision_images,frames),strict=True)}
            data[name]=sc
        pairs=[(data[layout+"-selected"],data[layout+"-candidate"]) for layout in ("table","sentences")]
        full = all(row["pictures"]==596 and not row["missing_frames"] for row in data.values())
        equivalent = all(s["against_selected_arrows"][k]["first_difference"] is None
                         for n,s in data.items() if n.endswith("-candidate")
                         for k in ("logical_turns","decision_pictures","camera_frames"))
        confirmed=all(not s["missing_press_receipts"] and not s["missing_sequence_receipts"] for s in data.values())
        passed = full and confirmed and equivalent and all(
            new["pickups"]>=old["pickups"]+3 and new["pictured_resets"]<=old["pictured_resets"] for old,new in pairs)
        result[seed]=dict(passed=passed,full_decision_grids=full,matching_candidate_routes=equivalent,
                          all_presses_have_following_receipts=confirmed,games=data)
    if "fresh-tall" in result and ("wide" in result or "tall" in result):
        original=result["wide" if "wide" in result else "tall"]["games"]["arrows-selected"]
        fresh=result["fresh-tall"]["games"]["arrows-selected"]
        assert fresh["seed"]!=original["seed"]
        assert fresh["events"][0]["new_food"]!=original["events"][0]["new_food"]
    return result

if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    p.add_argument("archives",type=Path)
    p.add_argument("output",type=Path)
    p.add_argument("--seeds",nargs="+",choices=SEEDS,default=list(SEEDS))
    p.add_argument("--check",action="store_true")
    a=p.parse_args()
    result=measure(a.archives,a.seeds)
    if a.check:
        assert json.loads(json.dumps(result))==read(a.output)
    else:
        save(a.output,result)
    for seed,v in result.items():
        print(seed,v["passed"],[(k,s["pickups"],s["pictured_resets"],s["missing_frames"],s["missing_press_receipts"]) for k,s in v["games"].items()])
