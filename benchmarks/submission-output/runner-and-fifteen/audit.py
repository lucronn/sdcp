"""Recount both outcomes and verify the original organizer packets and input receipts."""
import argparse
from functools import partial
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys
from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]


def read(path):
    return json.loads(path.read_bytes())


def audit(circuit, source, kit, reference, notebook, reverse, events=None):
    sys.path[:0]=[str(kit),str(source),str(BENCH/"unfamiliar-paddle"),str(BENCH/"dinosaur-runner")]
    import polars as pl
    from camera_replay import camera_turns, episodes
    from kaggle_evaluation.core.relay import Client
    from read_game import pictured_outcome, game_over_reader, templates
    pkg=read(HERE/"package.json")
    session=read(circuit/"practice.json")
    listener=read(circuit/"notebook/listening.json")
    if not session["notebook_sha256"]==listener["notebook_sha256"]==notebook or session["source_sha256"]!=pkg["agent"]:
        raise ValueError("Mixed circuit used different participant bytes")
    order=["board","field-a"] if reverse else ["field-a","board"]
    logs=read(circuit/"episode-camera.json")
    official=read(circuit/"gga_run_details.json")["per_game_results"]
    table=pl.read_parquet(circuit/"submission.parquet").to_dicts()
    assert order==session["game_order"]==[e["game"] for e in logs]==[e["game_id"] for e in official]
    assert sorted(table,key=lambda t:t["game_id"])==sorted([r["gateway_row"] for r in session["episodes"]],key=lambda t:t["game_id"])
    claim={k:listener[k] for k in ("pid","port","notebook_sha256")}
    assert all(e["listener"]==claim and e["first_frame"]==4 and e["first_action"]=={} and not e["published"] and e["checked"]==449 for e in logs)
    result={"notebook":notebook,"same_listener":True,"order":order,"games":{}}
    changes={}
    for (name,folder,steps),gateway in zip(episodes(circuit),official,strict=True):
        trial=read(folder/"practice.json")
        assert trial["game"]==name and trial["notebook_sha256"]==notebook and trial["source_sha256"]==pkg["agent"]
        assert trial["agent_errors"]==0 and trial["wall_capped_s"] is None
        assert steps==gateway["steps"]==449 and trial["game_s"]==gateway["elapsed_s"]==90
        assert gateway["status"]=="ok" and gateway["action_errors"]==gateway["dropped"]==0
        assert gateway["picture_stats"]["drawn"]==1800
        assert all(gateway["cadence_stats"][k]==0 for k in ("dropped","replaced","refused","relaunches","reloads"))
        timeline={}; wire=sha256(); controls=sha256(); prev=None; max_ms=0.
        for turn,ctx,obs,_,_ in camera_turns(folder,steps,Client("127.0.0.1").serialize_request):
            assert turn["frame"]==4+(0 if prev is None else prev["frame"])
            assert not {"title","genre","game_id"}.intersection(obs["info"])
            assert obs["info"]["fps"]==20 and obs["info"]["grid_frames"]==4
            receipt=turn["previous"]
            if prev is None:
                assert receipt=={}
            else:
                assert receipt["tool"]==prev["tool"] and receipt["ok"] and not receipt.get("error")
                assert not any(receipt.get(key) for key in ("dropped","replaced","notice"))
                assert prev["frame"]<=receipt["run_frame"]<=receipt["received_frame"]<=receipt["frame"]==turn["frame"]
            for stamp,jpeg in obs["frames"]:
                tick=round(stamp*20)
                key=sha256(jpeg).hexdigest()
                assert stamp==tick/20 and timeline.setdefault(tick,key)==key
            wire.update(bytes.fromhex(ctx["wire_sha256"]))
            controls.update(json.dumps([turn["tool"],turn["params"]],sort_keys=True,separators=(",",":")).encode()+b"\n")
            max_ms=max(max_ms,turn["relay_ms"]); prev=turn
        assert sorted(timeline)==list(range(1,1797)) and max_ms<200
        evidence={"decisions":steps,"frames":len(timeline),"due_receipts":steps-1,"max_reply_ms":max_ms,
                  "action_sha256":controls.hexdigest(),"requests_sha256":wire.hexdigest()}
        if name=="field-a":
            class Pictures:
                images=timeline
                def picture(self,frame):
                    with Image.open(folder/"pictures"/(self.images[frame]+".jpg")) as im:
                        return im.copy()
            row,_=pictured_outcome(Pictures(),{},templates(),game_over_reader())
            evidence.update(groups=len(row["clearances"]),first_collision_s=row["first_game_over"]/20,
                            last_readable_distance=row["peak_readable_distance"])
            changes[name]=[p["behind"] for p in row["clearances"]]
            assert (evidence["groups"],evidence["first_collision_s"])==(70,85.35)
        else:
            glyph=run_path(str(BENCH/"numbered-tiles/portable-digits/browser-regular/original_fixture.py"))
            reader={k:partial(glyph[k],height=4) for k in ("labels","decode")}
            measure=run_path(str(BENCH/"numbered-tiles/arrow-direction/measure.py"))
            labeled=measure["template"](reference,4,reader,folder=reference,cells=16)
            row,moves=measure["score_camera"](folder,4,"tile","combined",labeled,reader,trial,gateway,16)
            assert not row["faults"] and row["final"]==[*range(1,16),0] and len(moves)==55 and row["won_s"] is not None
            evidence.update(confirmed_slides=len(moves),won_s=row["won_s"],initial=row["initial"],final=row["final"])
            changes[name]=[m["frame"] for m in moves]
        result["games"][name]=evidence
    if events is not None:
        events.write_text(json.dumps(changes,indent=2)+"\n")
    return result


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("circuit","source","kit","reference"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    p.add_argument("notebook");p.add_argument("--reverse",action="store_true");p.add_argument("--events",type=Path)
    print(json.dumps(audit(**vars(p.parse_args())),indent=2))
