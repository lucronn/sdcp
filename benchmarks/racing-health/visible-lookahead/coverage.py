"""Count future car footprints that extend above the camera in authentic game requests."""
import argparse
from functools import lru_cache
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'visible-cap'))
from race_packets import CATALOG, restore


def describe(race, source, kit):
    sys.path[:0] = [str(source),str(kit)]
    import agent
    original = agent.footprint_route
    plans = []

    def full_plan(hit, gain, ys, shifts, columns, rows, x, y, prefix, **prices):
        steps = original(hit, gain, ys, shifts, columns, rows, x, y, len(shifts), **prices)
        if steps is None:
            raise RuntimeError('Compile the frozen notebook native helper before tracing plans.')
        centers = []
        for shift,move in zip(shifts,steps,strict=True):
            y += (0,0,0,-1,1)[move]
            centers.append(ys[y]-shift)
        plans.append(sum(center<8 for center in centers))
        return steps[:prefix]

    @lru_cache(maxsize=80)
    def jpeg(key):
        data = (race/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest()==key
        return data

    agent.footprint_route = full_plan
    try:
        participant = agent.Agent()
        matches = 0
        catalog = None
        packets = (race/'packets.jsonl').read_bytes().splitlines()
        controls = (race/'turns.jsonl').read_bytes().splitlines()
        for packet,line in zip(packets,controls,strict=True):
            packet = json.loads(packet)
            recorded = json.loads(line)
            catalog = packet.get(CATALOG,catalog)
            obs = SimpleNamespace(**restore(packet,catalog,jpeg))
            answer = participant.step(obs,catalog)
            matches += (answer.tool,answer.params)==(recorded['tool'],recorded['params'])
    finally:
        agent.footprint_route = original
    return dict(recorded_turns=len(controls),matching_controls=matches,plans=len(plans),
                partly_unseen=sum(n>0 for n in plans),unseen_ticks=sum(plans))


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for arg in ('race','source','kit'):
        p.add_argument(arg,type=Path)
    a = p.parse_args()
    print(json.dumps(describe(a.race.resolve(),a.source.resolve(),a.kit.resolve())))
