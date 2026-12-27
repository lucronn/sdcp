"""Replay the trial's actual JPEGs and identify the first diversion and its observed outcome."""
import argparse
import json
from pathlib import Path
import sys
from types import SimpleNamespace
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
QUAL = BENCH / "maze-flower-approach/shared-arrow/pictured-landings/qualification"
sys.path.insert(0, str(QUAL))
from measure import compare_day
sys.path.insert(0, str(BENCH / "maze-reserves/visible-charge"))
from outcomes import clean_receipt, frames, ledger, read, save


def replay(root, seconds):
    package = root/"packages/trial"
    sys.path[:0] = [str(package/"installed"), str(package/"kit")]
    import agent
    entry = read(package/"kit/games.json")["games"]["blarglike"]
    info = {k:entry[k] for k in ("controls","description")}
    info.update(width=1600,height=1000,fps=20,grid_frames=4)
    game = root/"games/trial"
    player = agent.Agent()
    records = []
    original = agent.DungeonReversals.diversion
    def watch(walk, cells, pos, stairs, charge, proposed):
        chosen = original(walk,cells,pos,stairs,charge,proposed)
        if chosen:
            history = [dict(position=x[2],charge=x[1],floor=x[0][0],stairs=x[0][1],nutrients=x[0][2])
                       for x in walk.steps]
            records.append(dict(frame=walk.high_frame,position=pos,stairs=stairs,charge=charge,
                                proposed=proposed,chosen=chosen,history=history))
        return chosen
    with patch.object(agent.DungeonReversals,"diversion",watch):
        for row, jpeg in frames(game/"decisions.zst",ledger(game)):
            info["remaining_s"] = round(max(0.0, seconds - row["seconds"]), 2)
            obs=SimpleNamespace(frame=row["frame"],elapsed_s=row["seconds"],image=jpeg,
                                info=info,last_action=row["previous"],held={"keys":[],"buttons":[]})
            action=player.step(obs,[])
            if (action.tool,action.params)!=(row["tool"],row["params"]):
                raise ValueError(f"Trial failed to reproduce frame {row['frame']}")
            if records and records[-1]["frame"] == row["frame"]:
                chosen = records[-1]["chosen"]
                if (row["tool"], row["params"]) != ("press_key", {"key": chosen}):
                    raise ValueError(f"The alternate step was not issued at frame {row['frame']}")
    return records


def score(root,case,study):
    config=read(study)
    seconds=config["seconds"]
    pins={role:study.parent/name for role,name in config["pins"].items()}
    pair=compare_day(case,root/"records",days=config["days"],pins=pins,seconds=seconds)
    rows={role:ledger(root/"games"/role) for role in ("parent","trial")}
    interventions=replay(root,seconds)
    for role,turns in rows.items():
        view=pair["players"][role]
        view["peak_200"]=max(r["hud"]["score"] for r in turns if r["seconds"]<200 and r.get("hud"))
        view["clean_acknowledgments"]=sum(clean_receipt(b,a) for a,b in zip(turns,turns[1:]))
        native,=read(root/"games"/role/"gga_run_details.json")["per_game_results"]
        if view["clean_acknowledgments"]!=len(turns)-1 or native["picture_stats"]["drawn"]!=20*seconds:
            pair["eligible"]=False
    fork=pair["first_different_action"]
    evidence=None
    if fork:
        frame=fork["frame"]
        mark=next((e for e in interventions if e["frame"]==frame),None)
        if mark:
            box=mark["history"]
            positions=[r["position"] for r in box]
            paid=all(a["charge"]-1==b["charge"] for a,b in zip(box,box[1:]))
            marked=(len(box)==4 and positions[:2]==positions[2:] and paid
                    and len({(r["floor"],r["stairs"],r["nutrients"]) for r in box})==1
                    and fork["selected"]==["press_key",{"key":mark["proposed"]}]
                    and fork["trial"]==["press_key",{"key":mark["chosen"]}] and fork["same_picture"])
            evidence=dict(confirmed=marked,**mark)
            floor=box[-1]["floor"]
            for role,turns in rows.items():
                future=[r for r in turns if r["frame"]>=frame and r.get("hud")]
                first=future[0]
                later=next((r for r in future if r["hud"]["floor"]==floor+1),None)
                landing=next((r for r in future if (r.get("maze_tiles") or "").find("@") not in (-1,mark["position"])),None)
                evidence[role]=dict(jpeg=first["image_sha256"],hud=first["hud"],exit_seconds=later["seconds"] if later else None,
                                    exit_hud=later["hud"] if later else None,first_landing=(
                                        dict(seconds=landing["seconds"],position=landing["maze_tiles"].index("@"),
                                             jpeg=landing["image_sha256"]) if landing else None))
    pair.update(interventions=interventions,first_diversion=evidence,
                matching_picture_prefix=next((i for i,(a,b) in enumerate(zip(rows["parent"],rows["trial"]))
                        if a["image_sha256"]!=b["image_sha256"]),len(rows["parent"])))
    return pair


if __name__=="__main__":
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root",type=Path)
    cli.add_argument("case")
    cli.add_argument("--study",type=Path,default=HERE/"study.json")
    a=cli.parse_args()
    result=score(a.root.resolve(),a.case,a.study.resolve())
    save(a.root/"evidence/score.json",result)
    print(result["eligible"],result["trial_minus_selected"],len(result["interventions"]),result["first_different_action"])
