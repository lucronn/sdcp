"""Replay the first different four-frame steering choice on the two trial cameras."""
import argparse
import json
from pathlib import Path
import sys

from study import HERE, read
from pair import save


def compare(linux, mac, players):
    sys.path[:0] = [str(players/'trial'),str(players/'kit'),str(HERE.parent/'pictured-car-center')]
    import agent
    from outline import native_center
    from score_ink import recorded_plan, read_picture

    folders = {'linux':linux/'s-trial', 'mac':mac/'s-trial'}
    turns = {host:[json.loads(line) for line in (path/'turns.jsonl').read_bytes().splitlines()]
             for host,path in folders.items()}
    rows = next((i, a, b) for i,(a,b) in enumerate(zip(turns['linux'],turns['mac'],strict=True))
                if (a['tool'],a['params']) != (b['tool'],b['params']))
    count, first, second = rows
    assert first['frame'] == second['frame']
    result = dict(matching_prior_controls=count, frame=first['frame'], hosts={})
    plans = {}
    for host,row in zip(folders,(first,second),strict=True):
        path = folders[host]
        key = row['image_sha256']
        params, _ = recorded_plan(agent,path,dict(frame=row['frame'],tool=row['tool'],params=row['params'],image=key))
        plans[host] = params
        independent = native_center(read_picture(path/'pictures'/(key+'.jpg')),params['player'][:2])
        result['hosts'][host] = dict(image=key,score=row['race_score'],player=list(params['player']),
                                    native_center=list(independent) if independent else None,
                                    control=list(agent.track_course(**params)))
    for host,other in (('linux','mac'),('mac','linux')):
        current,alternate = plans[host],plans[other]
        x,y,health = current['player']
        _,other_y,other_health = alternate['player']
        swaps = {k:{k:alternate[k]} for k in ('line','hazards','pickups')}
        swaps.update(only_y={'player':(x,other_y,health)},only_health={'player':(x,y,other_health)})
        result['hosts'][host]['steering_after_swap'] = {
            key:list(agent.track_course(**{**current,**change})) for key,change in swaps.items()}
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('linux','mac','players'):
        parser.add_argument(name,type=Path)
    parser.add_argument('--check',action='store_true')
    args = parser.parse_args()
    output = compare(args.linux.resolve(),args.mac.resolve(),args.players.resolve())
    if args.check:
        assert output == read(HERE/'cross-host.json')
    else:
        save(HERE/'cross-host.json',output)
