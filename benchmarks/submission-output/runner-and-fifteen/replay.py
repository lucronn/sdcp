"""Replay six historical first-attempt cameras through one combined notebook server."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]


def compare(runner, puzzle, package, kit, output):
    sys.path[:0]=[str(kit),str(package/"installed"),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns, participant
    from kaggle_evaluation.gga_gateway import _parse_action
    previous=[json.loads((s/"package.json").read_bytes()) for s in
              (BENCH/"dinosaur-runner/approach-timing",BENCH/"numbered-tiles/keyboard-shortcuts/confirmed-route")]
    order=[(r,folder,previous[i]) for a,b in (("original","development"),("a","fresh-gap"),("b","fresh-tile"))
           for i,(r,folder) in enumerate(((a,runner/(a+"-trial")),(b,puzzle/(b+"-trial")/"game")))]
    totals={}
    with participant(package/"installed",kit,package/"sdcp-contest.ipynb",output) as (client,identity):
        assert identity==json.loads((HERE/"package.json").read_bytes())["notebook"]
        for name,folder,parent in order:
            receipt=json.loads((folder/"practice.json").read_bytes())
            assert receipt["notebook_sha256"]==parent["notebook"] and receipt["source_sha256"]==parent["agent"]
            steps=receipt["steps"]
            assert steps=={"original":599,"a":299,"b":299}.get(name,449)
            actions,requests=sha256(),sha256()
            counts=0
            for turn,ctx,_,_,packet in camera_turns(folder,steps,client.serialize_request):
                reply=client.send("predict",packet)
                if (reply.get("meta") or {}).get("error") or not isinstance(reply.get("tool"),str):
                    raise RuntimeError(f"The notebook failed at {name}, frame {turn['frame']}")
                emitted=list(_parse_action(reply))
                if emitted!=[turn["tool"],turn["params"]]:
                    raise ValueError(f"Unexpected action on {name}, frame {turn['frame']}")
                counts+=1
                requests.update(bytes.fromhex(ctx["wire_sha256"]))
                actions.update(json.dumps(emitted,sort_keys=True,separators=(",",":")).encode()+b"\n")
            assert counts==steps
            totals[name]={"matching_actions":counts,"actions_sha256":actions.hexdigest(),"requests_sha256":requests.hexdigest()}
    return {"combined_notebook":identity,"episodes":totals,"matching_actions":sum(r["matching_actions"] for r in totals.values())}


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for n in ("runner","puzzle","package","kit","output"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    print(json.dumps(compare(**vars(p.parse_args())),indent=2))
