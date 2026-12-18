"""Reproduce the learned budgets, pictured pickups, paired scores and notebook selection."""
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
OLD=HERE.parent/'maze-exits'
sys.path.insert(0,str(OLD))
from check import accepted, check_run, first_change, ledger
from maze_pixels import read_picture, stationary_exit_charge


def minimum_charge(board, target):
    low,high=1,51
    while low<high:
        mid=(low+high)//2
        if stationary_exit_charge(board,mid)>=target:
            high=mid
        else:
            low=mid+1
    return low if low<=50 else None


def check_learning(trace, rows, photos):
    failure=trace['first_failure']
    dead=rows[failure['frame']]
    assert dead['image']==failure['image'] and dead['battery']==0
    chain=failure['chain']
    assert [s['floor'] for s in chain]==list(range(chain[0]['floor'],dead['floor']+1))
    assert [s['frame'] for s in chain]==sorted(s['frame'] for s in chain)
    exit_target=1
    after=None
    for s in reversed(chain):
        row=rows[s['frame']]
        assert (row['image'],row['floor'],row['battery'])==(s['image'],s['floor'],s['entry_charge'])
        board,hud=photos[s['image']]
        assert board==s['board'] and hud['battery']==s['entry_charge'] and hud['floor']==s['floor']
        assert s['exit_target']==exit_target
        required=minimum_charge(board,exit_target)
        if after is not None:
            gain=after['entry_charge']-s['entry_charge']
            assert s['charge_gain']==gain
            observed=max(1,exit_target-gain)
            required=observed if required is None else min(required,observed)
        else:
            assert s['charge_gain'] is None
        exit_target,after=required,s
    focus=trace['first_changed_decision']
    if focus:
        row=rows[focus['opening_frame']]
        board,hud=photos[focus['opening_image']]
        assert row['image']==focus['opening_image'] and row['floor']==hud['floor']==focus['floor']
        normalized=board.replace('f','.')
        assert sha256(normalized.encode()).hexdigest()==focus['opening_layout']
        sample=next(s for s in chain if s['floor']==focus['floor'] and s['board'].replace('f','.')==normalized)
        assert sample['exit_target']==focus['exit_target'] and dead['frame']<focus['opening_frame']<=focus['frame']


def check_frontier(events, rows, photos, pictures, floor):
    by_frame={r['frame']:r for r in rows}
    entries=[p for p in pictures if p['role']==f'floor-{floor} entry']
    assert [p['frame'] for p in entries]==[v['entry'] for v in events]
    success=False
    for i,(event,entry) in enumerate(zip(events,entries)):
        frame=event['entry']
        assert by_frame[frame]['battery']==event['charge']
        room_end=events[i+1]['entry'] if i+1<len(events) else rows[-1]['frame']+4
        later=[r for r in rows if frame<r['frame']<room_end and r['floor'] is not None and r['floor']!=floor]
        crossing=later[0]['frame'] if later and later[0]['floor']==floor+1 else None
        assert crossing==event['crossed']
        charge=stationary_exit_charge(photos[entry['sha256']][0],event['charge'])
        pickup=event['first_pickup']
        if pickup:
            old=by_frame[pickup['before']]
            new=by_frame[pickup['after']]
            issued=by_frame[pickup['issued']]
            assert frame<=old['frame']<new['frame']<room_end and new['frame']==old['frame']+4
            assert issued['key']==pickup['key'] and accepted(issued,by_frame[issued['frame']+4])
            a,h=photos[old['image']]
            b,j=photos[new['image']]
            p,q=a.index('@'),b.index('@')
            assert a[q]=='b' and abs(p%30-q%30)<=1
            assert {-30:'ArrowUp',30:'ArrowDown',-1:'ArrowLeft',1:'ArrowRight'}[q-p]==pickup['key']
            assert h['floor']==j['floor']==floor and h['nutrients']==j['nutrients']
            assert j['battery']==min(49,h['battery']+5)
            if crossing:
                assert new['frame']<=crossing
        success |= bool(charge>0 and crossing and pickup)
    return success


def main():
    report=json.loads((HERE/'comparison.json').read_text())
    photos={}
    for digest,relative in report['originals'].items():
        path=(HERE/relative).resolve()
        assert path.is_relative_to(HERE.parent) and path.name==digest+'.jpg'
        assert sha256(path.read_bytes()).hexdigest()==digest
        photos[digest]=read_picture(path)
    turns={}
    for name,info in report['runs'].items():
        folder=OLD if name.endswith('-before') else HERE
        turns[name]=ledger(folder/(name+'.csv.gz'))
        check_run(info,turns[name],photos)
    verified={}
    for name,comparison in report['comparisons'].items():
        before=name.split('-')[0]+'-before'
        trial=report['runs'][name]
        old=report['runs'][before]
        assert (trial['seed'],trial['opening_layout'])==(old['seed'],old['opening_layout'])
        diff=first_change(turns[before],turns[name])
        assert diff==comparison['first_change']
        clean=all(not x['missing_decisions'] and not any(x['errors'].values()) for x in (old,trial))
        clean &= diff['status']=='changed_control' and diff['before_accepted'] and diff['trial_accepted']
        evidence=comparison['learning']
        if evidence['first_failure'] is not None:
            check_learning(evidence,{r['frame']:r for r in turns[name]},photos)
        verified[name]=clean and evidence['first_changed_decision'] is not None
    frontier={n:check_frontier(v,turns[n],photos,report['runs'][n]['pictures'],14 if n.startswith('apr-') else 12)
              for n,v in report['frontier'].items()}
    for path in sorted(HERE.glob('*-replay.json')):
        film=json.loads(path.read_text())
        receipts={r['frame']:r for r in turns[film['run']]}
        for index,sequence in enumerate(film['frames']):
            assert [s['frame'] for s in sequence]==list(range(film['starts'][index],film['ends'][index]+4,4))
            assert all(receipts[s['frame']]['image']==s['image'] for s in sequence)
        assert receipts[film['ends'][0]]['battery']==0
        assert receipts[film['ends'][1]]['floor']==film['floor']+1
    independent=report['independent_selection']
    trial=report['runs']['apr-trial']
    passed=bool(verified['apr-trial'] and frontier['apr-trial'] and trial['peak_score']>252 and trial['max_floor']>=15
                and verified[independent] and report['runs'][independent]['peak_score']>=264)
    assert passed==report['promoted']
    print('Notebook selection:', 'use learned reserves' if passed else 'retain the previous notebook')


if __name__=='__main__':
    main()
