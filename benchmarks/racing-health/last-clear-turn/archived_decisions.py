"""Count the steering decisions affected on the released driver's original eight camera streams."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch

from study import HERE
from pair import inspect, read


def compare(root, players):
    sys.path[:0]=[str(players/'trial'),str(players/'kit')]
    import agent
    ids=read(HERE/'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==ids['trial']['agent']
    summary={}
    for name in ('s','e','f','o','p','stock','q','r'):
        race=root/name/(name+'-trial')
        assert read(race/'practice.json')['notebook_sha256']==ids['release']['notebook']
        originals=[json.loads(line) for line in (race/'turns.jsonl').read_bytes().splitlines()]
        active = {}
        tick = None
        actual_step = agent.Agent.step
        actual_filter = agent.reachable_race_refills
        def step(self, obs, tools):
            nonlocal tick
            tick=obs.frame
            return actual_step(self,obs,tools)
        def select(pickups,line,player):
            filtered=actual_filter(pickups,line,player)
            if filtered is not pickups and filtered!=pickups:
                active[tick]=player[2]
            return filtered
        with patch.object(agent.Agent,'step',step), patch.object(agent,'reachable_race_refills',select):
            replay=inspect(race,'trial',True,builds=ids)
        different=[]
        for old,new in zip(originals,replay['choices'],strict=True):
            assert old['frame']==new['frame'] and old['image_sha256']==new['image']
            if [old['tool'],old['params']]!=new['choice']:
                # Steering receives the filtered map after temporal bookkeeping.
                assert old['frame'] in active
                different.append(dict(frame=old['frame'],health=active[old['frame']],image=new['image']))
        assert len(originals)==len(different)+replay['matches']
        summary[name]=dict(delivered=len(originals),map_changes=len(active),changed=different)
    return summary


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('players',type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=compare(a.root.resolve(),a.players.resolve())
    path=HERE/'archived-decisions.json'
    if a.check:
        assert result==read(path)
    else:
        path.write_text(json.dumps(result,indent=2)+'\n')
    print({k:(r['delivered'],r['map_changes'],len(r['changed'])) for k,r in result.items()})
