"""Replay the exact notebook actions on the organizer's archived JPEG turns."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import sys


def replay(source, kit, episode):
    sys.path[:0] = [str(source), str(kit)]
    from agent import Agent
    from gga.protocol import Observation
    summary = json.loads((episode/"practice.json").read_bytes())
    assert sha256((source/"agent.py").read_bytes()).hexdigest()==summary["source_sha256"]
    packets=json.loads((episode/"pictures.json").read_bytes())
    turns=[json.loads(l) for l in (episode/"turns.jsonl").read_text().splitlines()]
    player=Agent()
    info=packets[0]["info"]
    cache={p.stem:p.read_bytes() for p in (episode/"pictures").glob("*.jpg")}
    for p,turn in zip(packets,turns,strict=True):
        seconds=p["seconds"]
        frame=p["frame"]
        frames=[(t,cache[key]) for t,key in p["recent"]]
        obs=Observation(image=cache[p["image"]],elapsed_s=seconds,
                        info={**info,"remaining_s":summary["game_s"]-seconds},frames=frames,
                        held=p["held"],last_action=turn["previous"],frame=frame)
        action=player.step(obs,None)
        if (action.tool,action.params)!=(turn["tool"],turn["params"]):
            raise ValueError(f"{episode.name} differs at frame {frame}")
    print(f"{episode.name}: reproduced {len(turns)} decisions")


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for name in ("source","kit","episode"):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    replay(args.source.resolve(),args.kit.resolve(),args.episode.resolve())
