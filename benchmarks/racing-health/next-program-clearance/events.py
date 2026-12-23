"""Record when the frozen driver admitted or discarded a partial reading in a live race."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from unittest.mock import patch
from courses import HERE
from pair import inspect, read, save


def events(race, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(race/'practice.json')['notebook_sha256']==builds['trial']['notebook']
    test=agent.coasting_track_contact
    rows={}
    def measured(hazards,player,obs,speed):
        admitted=test(hazards,player,obs,speed)
        row=dict(frame=obs.frame,picture=sha256(obs.image).hexdigest(),car=list(player),speed=speed,admitted=admitted)
        assert obs.frame not in rows or rows[obs.frame]==row
        rows[obs.frame]=row
        return admitted
    with patch.object(agent,'coasting_track_contact',measured):
        result=inspect(race,'trial',replay_only=True,builds=builds)
    assert len(result['choices'])==result['matches']
    return dict(controls=result['matches'],admitted=sum(r['admitted'] for r in rows.values()),events=list(rows.values()))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('race','source','kit','output'):cli.add_argument(name,type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=events(a.race.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check:assert result==read(a.output)
    else:save(a.output,result)
