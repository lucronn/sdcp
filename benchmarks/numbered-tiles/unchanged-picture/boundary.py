"""Check two identical opening packets and an in-game repeat through the normal Agent.step."""
import argparse
import json
from pathlib import Path
import sys
from hashlib import sha256
from unittest.mock import patch

HERE=Path(__file__).resolve().parent
def verify(source,kit,game):
    pin=json.loads((HERE/"package.json").read_bytes())
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==pin["agent"]
    sys.path[:0]=[str(source),str(kit),str(HERE.parents[1]/"unfamiliar-paddle")]
    import agent
    from camera_replay import camera_turns
    from gga.protocol import Observation
    from kaggle_evaluation.core.relay import Client
    turns=camera_turns(game,449,Client("127.0.0.1").serialize_request)
    first,wire,observation,tools,_=next(turns)
    assert first["frame"]==4 and not observation["last_action"]
    actor=agent.Agent()
    with patch.object(agent,"game_thumbnail",wraps=agent.game_thumbnail) as decode:
        prev=None
        for _ in range(2):
            fields={**observation,"image":memoryview(observation["image"]).tobytes()}
            action=actor.step(Observation(**fields),tools)
            assert [action.tool,action.params]==[first["tool"],first["params"]]
            assert actor.unfamiliar.ordered is not prev
            prev=actor.unfamiliar.ordered
        assert decode.call_count==2
        # This is the genuine second packet of the second episode.
        second,_,next_fields,next_tools,_=next(turns)
        result=actor.step(Observation(**next_fields),next_tools)
        assert [result.tool,result.params]==[second["tool"],second["params"]]
        expect=int(next_fields["image"]!=observation["image"])
        assert decode.call_count==2+expect
    return {"opening_wire":wire["wire_sha256"],"identical_episode_openings":2,"opening_decodes":2,
            "first_action":first["tool"],"next_packet_matches":True,"next_packet_decodes":expect}

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    for name in ("source","kit","game"):p.add_argument(name,type=lambda v:Path(v).resolve())
    print(json.dumps(verify(**vars(p.parse_args())),indent=2))
