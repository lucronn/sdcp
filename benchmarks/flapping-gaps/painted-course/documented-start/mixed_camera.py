"""Send the eight original episodes to the selected and experimental notebook endpoints."""
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent


def compare(recording,kit,selected,trial,output,*,trial_package=HERE/"package.json",trial_name="shared-start"):
    sys.path[:0]=[str(kit),str(selected/"installed"),str(HERE.parents[2]/"unfamiliar-paddle")]
    from camera_replay import camera_turns,episodes,participant
    from kaggle_evaluation.gga_gateway import _parse_action
    output.mkdir()
    games={}
    pins=(json.loads((HERE.parent/"players.json").read_bytes())["selected"],
          json.loads(trial_package.read_bytes())["notebook"])
    with ExitStack() as stack:
        clients=[]
        for folder,name,pin in zip((selected,trial),("selected",trial_name),pins,strict=True):
            client,book=stack.enter_context(participant(folder/"installed",kit,folder/"sdcp-contest.ipynb",output/name))
            if book!=pin:
                raise ValueError("Incorrect participant notebook")
            clients.append(client)
        for name,folder,count in episodes(recording):
            matched=total=0
            wire=sha256()
            diff=None
            for turn,ctx,_,_,req in camera_turns(folder,count,clients[0].serialize_request):
                actions=[]
                wire.update(bytes.fromhex(ctx["wire_sha256"]))
                for client in clients:
                    reply=client.send("predict",req)
                    if not isinstance(reply,dict) or not isinstance(reply.get("tool"),str) or (reply.get("meta") or {}).get("error"):
                        raise ValueError(f"Invalid reply in {name} at {turn['frame']}")
                    actions.append(_parse_action(reply))
                total+=1
                matched+=int(actions[0]==actions[1])
                if actions[0]!=actions[1] and diff is None:
                    diff={"frame":turn["frame"],"actions":actions}
            games[name]=dict(requests=total,matching_actions=matched,first_difference=diff,
                             ordered_request_digests_sha256=wire.hexdigest())
    return {"notebooks":pins,"games":games}


if __name__=="__main__":
    print(json.dumps(compare(*map(Path,sys.argv[1:])),indent=2))
