"""Explain an early changed request by reading both full routes on the identical archived camera."""
import argparse
from contextlib import nullcontext
from pathlib import Path
import sys
from unittest.mock import patch

from races import HERE
from pair import read,save
from single import selected


def compare(race,players,decisions):
    sys.path[:0]=[str(players/'trial'),str(players/'kit'),str(HERE.parent/'pictured-car-center')]
    import agent
    from score_ink import recorded_plan
    actual_cost=agent.racing_detour_ticks
    native_route=agent.footprint_route
    result={}
    for case,choice in decisions.items():
        result[case]={}
        for role in ('release','trial'):
            fact=dict(frame=choice['frame'],image=choice['image'],tool=choice[role][0],params=choice[role][1])
            condition=patch.object(agent,'racing_detour_ticks',lambda *args:0) if role=='release' else nullcontext()
            with condition:
                state,_=recorded_plan(agent,race,fact)
                x=choice['start_x'];center=choice['stripe'];budget=choice['budget']
                route=[]
                def whole(hazards,refills,ys,shifts,column_cost,row_cost,start_x,start_y,cadence,**prices):
                    moves=native_route(hazards,refills,ys,shifts,column_cost,row_cost,start_x,start_y,len(shifts),**prices)
                    assert moves is not None and len(moves)==len(shifts)
                    col,y=start_x,start_y
                    for tick,move in enumerate(moves):
                        dx,dy=((0,0),(-1,0),(1,0),(0,-1),(0,1))[move]
                        col+=dx;y+=dy
                        px=x+6*(col-start_x)
                        visible_y=ys[y]-shifts[tick]
                        least=actual_cost(x,px,center)
                        route.append(dict(move=move,x=px,y=ys[y],pictured_y=visible_y,minimum_off_ticks=least,
                            over_budget=least>budget,hazard=bool(hazards[visible_y] & (1<<col)),
                            refill=bool(refills[visible_y] & (1<<col))))
                    return moves[:cadence]
                with patch.object(agent,'footprint_route',whole):
                    first=agent.track_course(**state)
                with patch.object(agent,'footprint_route',lambda *a,**k:None):
                    portable=agent.track_course(**state)
                    with patch.object(agent,'np',None):
                        scalar=agent.track_course(**state)
                assert first==portable==scalar==[v['move'] for v in route[:4]]
                result[case][role]=dict(image=choice['image'],budget=budget,first=first,route=route,
                    over_budget_ticks=sum(v['over_budget'] for v in route),refill_ticks=sum(v['refill'] for v in route))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('race',type=Path);p.add_argument('players',type=Path)
    p.add_argument('--check',action='store_true');p.add_argument('--road-t',action='store_true');a=p.parse_args()
    decisions={'first':read(HERE/'archived.json')['t']['first']} if a.road_t else selected()
    data=compare(a.race.resolve(),a.players.resolve(),decisions)
    target=HERE/('t-routes.json' if a.road_t else 'routes.json')
    if a.check:assert data==read(target)
    else:save(target,data)
    print({case:{k:(v['over_budget_ticks'],v['refill_ticks']) for k,v in pair.items()} for case,pair in data.items()})
