"""Check the new reader on the six original post-impact camera pictures and accepted approach keys."""
import argparse
from hashlib import sha256
from pathlib import Path
import sys
from courses import HERE,HEALTH
from pair import read,save
sys.path.insert(0,str(HEALTH/'right-turn-clearance'))
from score import keys_at,parsed


def readings(previous, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    import agent
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==read(HERE/'builds.json')['trial']['agent']
    result={}
    for life,frame in ((1,896),(2,1812)):
        for duration in ('control','double','triple'):
            name='control' if duration=='control' else f'life{life}-{duration}'
            race=previous/name/'holdout4-player'
            turns={r['frame']:r for r in parsed(race,'turns.jsonl')}
            def picture(t):
                key=turns[t]['image_sha256']
                raw=(race/'pictures'/(key+'.jpg')).read_bytes()
                assert sha256(raw).hexdigest()==key
                return agent.race_colors(agent.track_image(raw))
            last=picture(frame-4)
            prior=agent.track_player(last.car,last.filled)
            keys=keys_at(race,frame-8)
            near=(prior[0]+agent.TRACK_SPEED*sum(('ArrowRight' in k)-('ArrowLeft' in k) for k in keys),
                  prior[1]+agent.TRACK_SPEED*sum(('ArrowDown' in k)-('ArrowUp' in k) for k in keys))
            current=picture(frame)
            old=agent.track_player(current.car,current.filled,near)
            new=agent.impact_car(current,near,old)
            def coords(car):
                return list(car) if car is not None else None
            result[f'life{life}-{duration}']=dict(frame=frame,image=turns[frame]['image_sha256'],
                        previous=coords(prior),keys=keys,search=list(near),old=coords(old),new=coords(new))
    return result


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for arg in ('previous','source','kit'):
        cli.add_argument(arg,type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=readings(a.previous,a.source,a.kit)
    if a.check:
        assert result==read(HERE/'readings.json')
    else:
        save(HERE/'readings.json',result)
