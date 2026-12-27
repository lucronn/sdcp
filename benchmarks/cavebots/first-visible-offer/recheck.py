"""Restore both players' real organizer requests and reproduce their controls from the game pictures."""
from hashlib import sha256
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path[:0] = [str(BENCH/"unfamiliar-paddle"),str(HERE.parent/"sampled-block-votes")]
from camera_replay import verified_pictures
from benchmark import installed, new_player
from build_read_diagnostic import pictures


def replay(folder, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    from kaggle_evaluation.core.relay import Client
    serialize=Client("127.0.0.1").serialize_request
    data=json.loads((folder/"practice.json").read_bytes())
    assert sha256((source.parent/"sdcp-contest.ipynb").read_bytes()).hexdigest()==data["notebook_sha256"]
    frames=verified_pictures(folder,20,serialize)
    assert list(frames)==list(range(1,4*data["steps"]+1))
    # Locally installed release sources from the package builder sit beside their
    # notebook. The Ubuntu source stage uses the same parent/child shape.
    player=new_player(installed(source,"replay_cave_participant"))
    for i,(obs,action) in enumerate(pictures(folder),1):
        assert obs.frame==4*i
        answer=player.step(obs,[])
        if (answer.tool,answer.params)!=action:
            raise ValueError(f"Control differs on original frame {obs.frame}")
    assert i==data["steps"]
    return {"wire_requests":i,"reproduced_controls":i,"unique_frame_times":len(frames),"notebook":data["notebook_sha256"]}


if __name__=="__main__":
    folder,source,kit=map(Path,sys.argv[1:])
    print(json.dumps(replay(folder,source,kit),indent=2))
