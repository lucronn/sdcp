"""Read all eighteen native race scorecards and apply the preregistered transfer criteria."""
import argparse
from pathlib import Path
import sys

from triplets import HERE,ROLES,ORDERS,COURSES
sys.path.insert(0,str(HERE.parent))
from assess import across_lives,steering
from card_sheet import sheet
from race_scorecards import audited_roads
from pair import read,save


def compare(root,players):
    sys.path[:0]=[str(players/'release'),str(players/'kit')]
    from agent import track_image
    from race_score import read_race_score
    rows=audited_roads(root,read(HERE/'card-labels.json'),HERE,COURSES,roles=ROLES)
    old=read(HERE.parent.parent/'last-clear-turn/results.json')['roads']
    seen={r['release']['layout'] for r in old.values()}
    earlier=read(HERE.parent.parent/'refill-value/results.json')['roads']
    seen.update(r['release']['layout'] for r in earlier.values())
    paths={}
    for name,road in rows.items():
        host=read(root/name/'host.json')
        assert host['order']==list(ORDERS[name])
        if name in ('w','x'):
            assert road['release']['layout'] not in seen
        else:
            assert road['release']['layout']==old[name]['release']['layout']
        paths[name]={}
        for role,row in road.items():
            folder=root/name/(name+'-'+role)
            row['all_lives']=across_lives(folder,row['cards'],track_image,read_race_score)
            row['first_life']=row['cards'][0] if row['cards'] else row['all_lives']['final_score']
            if role!='release':
                paths[name][role]=steering(root/name/(name+'-release'),folder)
    assert len({r['release']['layout'] for r in rows.values()})==len(rows)
    totals={}
    for group,names in [('known_safety',('f','stock')),('fresh',('w','x')),('all',tuple(COURSES))]:
        totals[group]={}
        for role in ROLES:
            races=[rows[n][role] for n in names]
            points=[r['all_lives']['total'] for r in races]
            totals[group][role]={key:sum(r[key] for r in races) for key in ('best','crashes','controls','missing')}
            totals[group][role]['across_lives']=sum(points) if None not in points else None
    checks={}
    for role in ('returning','other'):
        fresh=totals['fresh'];known=totals['known_safety']
        checks[role]=dict(clocks=all(r[k]['complete'] for r in rows.values() for k in ('release',role)),
            s_crash_free=rows['s'][role]['crashes']==0,s_points=rows['s'][role]['best']>=rows['s']['release']['best'],
            t_crash_free=rows['t'][role]['crashes']==0,t_gain=rows['t'][role]['best']>rows['t']['release']['best'],
            known_no_crashes=known[role]['crashes']==0,known_points=known[role]['best']>=known['release']['best'],
            fresh_crashes=fresh[role]['crashes']<=fresh['release']['crashes'],fresh_points=fresh[role]['best']>=fresh['release']['best'])
    return dict(roads=rows,totals=totals,paths=paths,checks=checks,
                qualified=[r for r,criteria in checks.items() if all(criteria.values())])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('players',type=Path)
    p.add_argument('--cards',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args()
    root=a.root.resolve()
    if a.cards:
        sheet(root,HERE/'scorecards.png',races=[(n,r,root/n/(n+'-'+r)) for n in COURSES for r in ROLES])
    else:
        data=compare(root,a.players.resolve())
        if a.check:assert data==read(HERE/'results.json')
        else:save(HERE/'results.json',data)
        print(data['checks'],data['qualified'])
