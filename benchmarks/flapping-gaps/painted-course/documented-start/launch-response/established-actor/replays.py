"""Compare the corroborated opening against all controls from six specified flights."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from trials import BENCH,load


def replays(mac,linux,sdk,trial,out):
    sys.path[:0]=[str(sdk),str(trial/"installed"),str(BENCH/"unfamiliar-paddle")]
    from camera_replay import camera_turns,participant
    from kaggle_evaluation.gga_gateway import _parse_action
    revised=load(HERE.parent/"package.json")["notebook"]
    previous=load(HERE.parents[1]/"package.json")["notebook"]
    book=trial/"sdcp-contest.ipynb"
    if sha256(book.read_bytes()).hexdigest()!=load(HERE/"package.json")["notebook"]:
        raise ValueError("Unexpected participant")
    out.mkdir()
    results={}
    for name,folder,pin in [
        *((n,mac/(n+"-revised"),revised) for n in ("april30","may9","april8","april19")),
        ("may21",mac/"may21-parent",previous),("ubuntu-april30",linux/"april30-revised",revised)]:
        record=load(folder/"practice.json")
        if record["notebook_sha256"]!=pin or record["steps"]!=149:
            raise ValueError("Incorrect game reference")
        matches=0
        first=None
        wire=sha256()
        with participant(trial/"installed",sdk,book,out/name) as (client,_):
            for turn,ctx,_,_,req in camera_turns(folder,149,client.serialize_request):
                wire.update(bytes.fromhex(ctx["wire_sha256"]))
                reply=client.send("predict",req)
                if (reply.get("meta") or {}).get("error"):
                    raise ValueError(f"Agent error at frame {turn['frame']}")
                action=_parse_action(reply)
                if list(action)==[turn["tool"],turn["params"]]:
                    matches+=1
                elif first is None:
                    first={"frame":turn["frame"],"previous":[turn["tool"],turn["params"]],"revised":action}
        results[name]=dict(reference_notebook=pin,requests=149,matching=matches,first_difference=first,
                           ordered_request_digests_sha256=wire.hexdigest())
    return results


if __name__=="__main__":
    print(json.dumps(replays(*map(Path,sys.argv[1:])),indent=2))
