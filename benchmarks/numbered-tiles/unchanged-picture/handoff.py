"""Replay the original runner and puzzle through one real entrant process after Kaggle's save."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]

def replay(circuit,kit,package,server):
    sys.path[:0]=[str(package/"installed"),str(kit),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns,episodes,participant
    from kaggle_evaluation.gga_gateway import _parse_action
    def read(path):return json.loads(path.read_bytes())
    baseline=read(BENCH/"submission-output/runner-and-fifteen/mac-runner-first.json")
    expected=read(HERE/"kaggle/hosted.json")["returned_sha256"]
    assert sha256((package/"installed/agent.py").read_bytes()).hexdigest()==read(HERE/"package.json")["agent"]
    games={}
    with participant(package/"installed",kit,package/"sdcp-contest.ipynb",server) as (client,identity):
        assert identity==expected
        for name,folder,steps in episodes(circuit):
            pin=baseline["games"][name]
            assert read(folder/"practice.json")["notebook_sha256"]==baseline["notebook"]
            assert pin["decisions"]==steps
            wire,controls=sha256(),sha256()
            for turn,ctx,_,_,packet in camera_turns(folder,steps,client.serialize_request):
                sent=client.send("predict",packet)
                assert not (sent.get("meta") or {}).get("error")
                action=list(_parse_action(sent))
                assert action==[turn["tool"],turn["params"]],(name,turn["frame"])
                wire.update(bytes.fromhex(ctx["wire_sha256"]))
                controls.update(json.dumps(action,sort_keys=True,separators=(",",":")).encode()+b"\n")
            assert wire.hexdigest()==pin["requests_sha256"] and controls.hexdigest()==pin["action_sha256"]
            games[name]={"matched_actions":steps,"requests_sha256":wire.hexdigest(),"actions_sha256":controls.hexdigest()}
    assert list(games)==baseline["order"]
    return {"kaggle_returned":expected,"episodes":games,"one_server":True}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("circuit","kit","package","server"):p.add_argument(name,type=lambda v:Path(v).resolve())
    print(json.dumps(replay(**vars(p.parse_args())),indent=2))
