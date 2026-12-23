"""Read the observed refill and return behavior after the one-command departure experiment."""
import argparse
from pathlib import Path
import sys
from unittest.mock import patch

from races import HERE
from single import selected
from pair import inspect,read,save
from probe_results import parsed


def examine(release,changed,players):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    import agent
    initial=selected()['departure']['frame']
    groups={'release':release,'single_wait':changed}
    turns={k:{r['frame']:r for r in parsed(f,'turns.jsonl')} for k,f in groups.items()}
    stop=min(t for rows in turns.values() for t,r in rows.items() if t>initial and r['race_screen']=='menu')
    measure=agent.RaceScroll.return_pickups
    result={}
    for key,folder in groups.items():
        rows=[]
        def record(self,colors,player,frame,cadence,speed):
            before=self.prior_pickups
            chosen=measure(self,colors,player,frame,cadence,speed)
            if initial<=frame<stop and before and before[:2]==(frame,cadence) and player is not None:
                prior=before[2]
                crossed=agent.crossed_blue_square(before[3],prior,player,cadence,speed)
                rows.append(dict(frame=frame,image=turns[key][frame]['image_sha256'],car=list(player),
                                 crossed_blue=crossed,health_gain=player[2]-prior[2],return_until=self.return_until))
            return chosen
        with patch.object(agent.RaceScroll,'return_pickups',record):
            replay=inspect(folder,'release',True,builds=read(HERE/'builds.json'))
        assert replay['matches']==len(turns[key])-(key=='single_wait')
        result[key]=rows
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for k in ('release','changed','players'):p.add_argument(k,type=Path)
    p.add_argument('--check',action='store_true');a=p.parse_args()
    r=examine(a.release.resolve(),a.changed.resolve(),a.players.resolve())
    if a.check:assert r==read(HERE/'pickup.json')
    else:save(HERE/'pickup.json',r)
    print({label:[v['frame'] for v in rows if v['crossed_blue'] and v['health_gain']>=1/13] for label,rows in r.items()})
