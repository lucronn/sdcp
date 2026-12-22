"""Compare accepted controls, game overs and photographed scores against the registered criteria."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
from math import ceil
import json
from pathlib import Path
import subprocess
import sys

from pair import HERE, PAIRS, SOURCE, read
from cards import cards,lines
from measure import first_change,live_inputs


def run_reader(race,sources,role,other=False, *, builds_file=None):
    cmd=[sys.executable,HERE/'inspect_race.py',race,sources/role,sources/'kit',role]
    if builds_file is not None:
        cmd.extend(['--builds',builds_file])
    if other:
        cmd.append('--other')
    return json.loads(subprocess.check_output(cmd))


def host_receipt(folder,name,order, *, study=HERE):
    from run import BENCH
    host=read(folder/'host.json')
    files=read(BENCH/'submission-output/public-roster/hosted-linux/inputs.json')
    assert (host['name'],host['system'],host['machine'])==(name,'Linux','x86_64')
    assert host['kit']==files['commit'] and host['files']==len(files['files']) and host['source']==SOURCE
    assert host['builds']==read(study/'builds.json') and host['github_run']
    first,second=host['schedule']
    assert [first['role'],second['role']]==list(order)
    assert first['start']<first['end']<=second['start']<second['end']
    for role,count in [('release',554),('trial',558)]:
        log=(folder/(role+'-tests.log')).read_text()
        assert f'Ran {count} tests' in log and log.rstrip().endswith('OK') and 'skipped' not in log
    return host['github_run']


def road_result(folder,name,sources,labels, *, study=HERE, courses=PAIRS):
    seed,minutes,first=courses[name]
    job=host_receipt(folder,name,(first,'trial' if first=='release' else 'release'),study=study)
    path={role:folder/(name+'-'+role) for role in ('release','trial')}
    with ThreadPoolExecutor(max_workers=3) as pool:
        pending={role:pool.submit(run_reader,p,sources,role,builds_file=study/'builds.json') for role,p in path.items()}
        other=pool.submit(run_reader,path['release'],sources,'trial',True,builds_file=study/'builds.json')
    result={};choices={}
    for role,p in path.items():
        row=pending[role].result()
        choices[role]=row.pop('choices')
        row.pop('window')
        receipt=read(p/'practice.json')
        timings=sorted(turn['relay_ms'] for turn in lines(p/'turns.jsonl'))
        row['relay_ms']={f'p{n}':timings[ceil(len(timings)*n/100)-1] for n in (50,95)}
        assert row['course']==(seed or 'stock') and row['gateway_seed']==3987577535
        assert receipt['practice_date']=='2026-07-23' and receipt['minutes']==minutes
        expected=int(1200*minutes)
        row['complete']=row['complete'] and row['matched']==row['turns']==expected//4-1 and row['drawn']==expected
        menu=[dict(**entry,points=labels[entry['score_crop']]) for entry,_ in cards(p)]
        assert all(type(card['points']) is int and card['points']>=0 for card in menu)
        assert len(menu)==row['game_overs']==len(receipt['racing']['completed_hud_peaks'])
        assert len(row['native_crashes'])==len(menu)
        for onset,card in zip(row['native_crashes'],menu,strict=True):
            assert 0<=card['frame']-onset['frame']<4
        row['cards']=menu
        row['hud_best']=max(n for n in [*receipt['racing']['completed_hud_peaks'],receipt['racing']['ongoing_score']] if n is not None)
        photo=receipt['racing_peak_picture']
        assert sha256((p/photo['image']).read_bytes()).hexdigest()==photo['sha256']
        assert photo['score']==receipt['racing']['best_visible']
        row['best']=max(receipt['racing']['best_visible'],*(c['points'] for c in menu),row['hud_best'])
        result[role]=row
    change=first_change(choices['release'],choices['trial'])
    same=other.result()
    return dict(capture=job,release=result['release'],trial=result['trial'],
                score_gain=result['trial']['best']-result['release']['best'],
                extra_game_overs=result['trial']['game_overs']-result['release']['game_overs'],
                first_live_change=change,live_inputs=live_inputs(folder,name,change),
                first_same_request_change=first_change(choices['release'],same['choices']),
                same_request_changes=len(choices['release'])-same['matches'])


def measure(root,sources):
    labels=read(HERE/'card-labels.json')
    roads={n:road_result(root/n,n,sources,labels) for n in PAIRS}
    used={c['score_crop'] for v in roads.values() for r in ('release','trial') for c in v[r]['cards']}
    assert used==set(labels)
    e=roads['e']['release']
    gates=dict(complete=all(v[role]['complete'] for v in roads.values() for role in ('release','trial')),
               release_repeated=(e['game_overs'],e['hud_best'],e['final'],roads['a']['release']['best'],roads['stock']['release']['best'])==(5,117,86,165,169),
               e_fewer_game_overs=roads['e']['extra_game_overs']<0,e_better_score=roads['e']['score_gain']>0,
               fresh_total=roads['f']['score_gain']+roads['g']['score_gain']>=0,
               fresh_game_overs=all(roads[n]['extra_game_overs']<=0 for n in ('f','g')),
               a_and_stock_hold=all(roads[n]['score_gain']>=0 and roads[n]['extra_game_overs']<=0 for n in ('a','stock')))
    return dict(roads=roads,gates=gates,qualifies_for_stock=all(gates.values()))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('races','sources','output'):
        p.add_argument(name,type=Path)
    args=p.parse_args()
    result=measure(args.races.resolve(),args.sources.resolve())
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print(result['gates'])
