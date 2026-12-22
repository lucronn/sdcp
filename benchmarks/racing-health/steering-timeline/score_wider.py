"""Apply the recorded longer race and stock regression criteria."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import json
from measure import replay
from run import HERE, read, SOURCE
from stock_outcome import compare
from wider import ROADS, STOCK


def wider_result(folder,sources):
    host=read(folder/'host.json')
    assert host['arch']=='x86_64' and host['system']=='Linux' and host['source']==SOURCE
    assert host['builds']==read(HERE/'builds.json')
    schedule=host['schedule']
    assert [(x['name'],x['role']) for x in schedule]==ROADS+STOCK
    assert all(a['start']<a['end']<=b['start'] for a,b in zip(schedule,schedule[1:]))
    pairs={}
    with ThreadPoolExecutor(max_workers=3) as pool:
        jobs={(name,role):pool.submit(replay,folder/(name+'-'+role),sources,role) for name,role in ROADS}
        for road,seed in [('long-a',314159),('long-e',173205)]:
            runs={role:jobs[road,role].result() for role in ('release','trial')}
            for row in runs.values():
                assert row['course']==seed
                row.pop('window');row.pop('choices')
            pairs[road]=runs
    stock={name:compare(folder,sources,name) for name,role in STOCK if role=='release'}
    gain=sum(r['trial']['final']-r['release']['final'] for r in pairs.values())
    gates=dict(complete=all(s['complete'] and s['matched']==s['turns']==599 and s['drawn']==2400 and s['native_frames']==2396
                            for r in pairs.values() for s in r.values()),
               improved_total=gain>0,no_extra_game_over=all(r['trial']['game_overs']<=r['release']['game_overs'] for r in pairs.values()),
               matched_stock=all(s['passed'] for s in stock.values()))
    return dict(capture=host['github_run'],roads=pairs,stock=stock,total_gain=gain,gates=gates,promote=all(gates.values()))


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    for name in ('races','sources','output'):
        parser.add_argument(name,type=Path)
    a=parser.parse_args()
    a.output.write_text(json.dumps(wider_result(a.races.resolve(),a.sources.resolve()),indent=2)+'\n')
