"""Run the trial on each released driver's exact sequence of pictures and queued controls."""
import argparse
import json
from pathlib import Path
import sys
from study import COURSES, HERE
from pair import inspect, read


def compare(races,players,study=HERE):
    sys.path[:0]=[str(players/'trial'),str(players/'kit')]
    import agent
    from hashlib import sha256
    builds=read(study/'builds.json')
    assert sha256(Path(agent.__file__).read_bytes()).hexdigest()==builds['trial']['agent']
    reports={}
    for road in COURSES:
        race=races/road/(road+'-release')
        assert read(race/'practice.json')['notebook_sha256']==builds['release']['notebook']
        result=inspect(race,'trial',True,builds=builds)
        turns=[json.loads(line) for line in (race/'turns.jsonl').read_bytes().splitlines()]
        changed=[]
        for turn,original in zip(result['choices'],turns,strict=True):
            assert turn['frame']==original['frame']
            if turn['choice']!=[original['tool'],original['params']]:
                changed.append(turn['frame'])
        assert len(turns)-len(changed)==result['matches']
        reports[road]=dict(controls=len(turns),changed=len(changed),frames=changed)
    return reports


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('races',type=Path)
    p.add_argument('players',type=Path)
    p.add_argument('--entrant',type=Path,default=HERE,help='Study directory containing the new entrant hashes.')
    a=p.parse_args()
    print(json.dumps(compare(a.races.resolve(),a.players.resolve(),a.entrant.resolve()),indent=2))
