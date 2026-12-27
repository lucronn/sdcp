"""Check the registered board thresholds, public controls and the exact private Kaggle build."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())


def qualify():
    selected=read("../ring-stacking/confirmed-moves/package.json")["notebook"]
    trial=read("package.json")
    output={"notebook":trial["notebook"],"previous":selected,"thresholds":{"wide":6,"narrow":6,"circles":4},"hosts":{}}
    assert trial["installed_tests"]==1005
    for host in ("mac","ubuntu"):
        runs=read(host+"-results.json")
        results={}
        for case,threshold in output["thresholds"].items():
            baseline,revision=(runs[role+"-"+case] for role in ("selected","trial"))
            category="confirmed new level" if case=="circles" else "confirmed new board"
            confirmed=revision["outcomes"].get(category,0)
            for entry,pin in ((baseline,selected),(revision,trial["notebook"])):
                assert entry["notebook"]==pin and entry["case"]==case and entry["seed"]==baseline["seed"]
            complete=all((v["decisions"],v["receipts"],v["applied"],v["agent_errors"],v["missed_ticks"],v["refused"],v["dropped"])
                         ==(149,148,148,0,0,0,0) for v in (baseline,revision))
            gains=confirmed>=threshold and confirmed>baseline["outcomes"].get(category,0)
            results[case]={"previous_clicks":baseline["actions"].get("click",0),"confirmed":confirmed,"threshold":threshold,
                           "incorrect_contacts":revision["outcomes"].get("incorrect contact",0),
                           "unresolved_or_off_grid":{k:n for k,n in revision["outcomes"].items() if k not in (category,"incorrect contact")},
                           "complete_schedule":complete,"meets_goal":gains}
        output["hosts"][host]=results
    public=read("public-starters.json")
    hosted=read("kaggle/hosted.json")
    for circuit in [public["first"],*public["supplemental"].values()]:
        assert circuit["driver"]==trial["notebook"] and circuit["comparison"]==selected
    assert hosted["release_notebook"]==trial["notebook"] and hosted["is_private"] and not hosted["enable_internet"]
    assert hosted["status"]=="COMPLETE" and hosted["competition_sources"]==["generalist-gaming-agent"]
    assert len(trial["native_helpers"])==7 and trial["native_helpers"]==hosted["compiled_helpers_in_output"]
    records=[read(f"kaggle/{case}-replay.json") for case in output["thresholds"]]
    assert all(p["status"]=="matched" and p["notebook"]==hosted["returned_sha256"] and
               p["verified_requests"]==p["matching_controls"]==149 for p in records)
    output["kaggle_returned_decisions_matched"]=sum(p["matching_controls"] for p in records)
    first=public["first"]
    additional=public["supplemental"]
    output["first_public_circuit"]={"observed":first["observed"],"matched":first["matched"],
            "missing":{game:r["missing_frames"] for game,r in first["games"].items() if r["missing_frames"]}}
    output["supplemental_public_circuits"]={game:{"observed":r["observed"],"matched":r["matched"],
            "missing":r["games"][game]["missing_frames"]} for game,r in additional.items()}
    output["public_controls_preserved"]=all(c["status"]=="matched_observations" and c["first_stop"] is None
            and c["observed"]==c["matched"] for c in [first,*additional.values()])
    for game,frames in output["first_public_circuit"]["missing"].items():
        if game not in additional:
            output["public_controls_preserved"]=False
            continue
        follow=additional[game]["games"][game]
        assert first["games"][game]["seed"]==follow["seed"]
        if set(frames)&set(follow["missing_frames"]):
            output["public_controls_preserved"]=False
    output["qualified"]=(output["public_controls_preserved"] and all(
        case["complete_schedule"] and case["meets_goal"] and case["incorrect_contacts"]==0
        for games in output["hosts"].values() for case in games.values()))
    return output


if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
