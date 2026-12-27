"""Verify the originally registered live menu and tile-choice requirements."""
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent


def read(filename):
    return json.loads((HERE/filename).read_bytes())


def qualify():
    old=read("../package.json")["notebook"]
    new=read("package.json")
    selected=read("../../ring-stacking/confirmed-moves/package.json")["notebook"]
    report={"candidate":new["notebook"],"first_color":old,"selected_at_freeze":selected,"hosts":{}}
    for host in ("mac","ubuntu"):
        games=read(host+"-results.json")
        table={}
        for case in ("landscape","portrait"):
            a,b=(games[r+"-"+case] for r in ("first","revised"))
            assert (a["notebook"],b["notebook"])==(old,new["notebook"])
            assert a["seed"]==b["seed"] and a["opening"]["first_image"]==b["opening"]["first_image"]
            assert a["case"]==b["case"]==case and a["seconds"]==b["seconds"]==30
            for role,card in (("first",a),("revised",b)):
                opening=card["opening"]["confirmed"]
                assert card["outcomes"].get("opened pictured game",0)==int(opening)
                confirmed=card["outcomes"].get("confirmed new board",0)
                errors=card["outcomes"].get("incorrect contact",0)
                assert card["actions"].get("click",0)==sum(card["outcomes"].values())
                table[role+"-"+case]={"opened":opening,"first_grid_s":card["opening"].get("first_grid_s"),
                     "confirmed_tiles":confirmed,"incorrect_contacts":errors,"missed_decisions":card["missed_ticks"],
                     "decisions":card["decisions"],"receipts":card["receipts"],
                     "meets_registered_goal":bool(opening and confirmed>=6 and errors==0)}
        report["hosts"][host]=table
    fresh=all(report["hosts"][host]["revised-"+case]["meets_registered_goal"]
              for host in report["hosts"] for case in ("landscape","portrait"))
    starter=read("public-starters.json")
    for c in [starter["first"],*starter["supplemental"].values()]:
        assert (c["driver"],c["comparison"])==(new["notebook"],selected)
    public=all(c["status"]=="matched_observations" and c["first_stop"] is None and c["matched"]==c["observed"]
               for c in [starter["first"],*starter["supplemental"].values()])
    first=starter["first"]
    for game,card in first["games"].items():
        missing=card["missing_frames"]
        if missing:
            supplement=starter["supplemental"].get(game)
            if supplement is None:
                public=False
                continue
            extra=supplement["games"][game]
            assert extra["seed"]==card["seed"]
            public=public and not (set(missing)&set(extra["missing_frames"]))
    report["public"]={"observed":first["observed"],"matched":first["matched"],
                      "supplemental":{k:{"matched":v["matched"],"observed":v["observed"]} for k,v in starter["supplemental"].items()},
                      "controls_preserved":bool(public)}
    original=read("circle-replay.json")
    ring=read("ring-replay.json")
    assert all(r["status"]=="matched" and r["notebook"]==new["notebook"] for r in (original,ring))
    assert original["verified_requests"]==original["matching_controls"]==149
    assert ring["verified_requests"]==ring["matching_controls"]==299
    report["circle_replay"]=original["matching_controls"]
    report["ring_replay"]=ring["matching_controls"]
    hosted=read("kaggle/hosted.json")
    assert hosted["release_notebook"]==new["notebook"] and hosted["status"]=="COMPLETE" and hosted["is_private"] and not hosted["enable_internet"]
    assert hosted["competition_sources"]==["generalist-gaming-agent"] and hosted["compiled_helpers_in_output"]==new["native_helpers"]
    replayed=0
    for case in ("landscape","portrait","circles"):
        replay=read("kaggle/"+case+"-replay.json")
        assert replay["status"]=="matched" and replay["notebook"]==hosted["returned_sha256"]
        expected=report["hosts"]["mac"]["revised-"+case]["decisions"] if case!="circles" else 149
        assert replay["verified_requests"]==replay["matching_controls"]==expected
        replayed+=expected
    report["kaggle_returned_controls"]=replayed
    controls=read("changed-buttons.json")
    assert controls["original_image"]==read("archived-openers.json")["ubuntu-wide"]["first"]["image"]
    altered=controls["altered_camera_controls"]
    expected={"reencoded":"click","moved button":"click","blank label":"skip","alternate label":"skip","two buttons":"skip"}
    assert set(altered)==set(expected)
    report["altered_menu_checks"]={name:card["pass"] and card["tool"]==expected[name] for name,card in altered.items()}
    report["qualified"]=bool(fresh and public and all(report["altered_menu_checks"].values()))
    return report


if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
