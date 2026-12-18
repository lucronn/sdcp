"""Reconcile both hosts and the independent organizer practice ledgers."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
from statistics import median
import sys

def load(root,name):
    p=root/name
    data=p.read_bytes()
    return json.loads(gzip.decompress(data) if name.endswith('.gz') else data)

def evaluate(root):
    frozen=load(root,'frozen.json')
    ref,trial=frozen['selected'],frozen['candidate']
    optics={}
    perf={}
    cpu_ok=True
    host_optics=[]
    for host in ('mac','linux'):
        photo=load(root,host+'-optics.json.gz')
        host_optics.append(photo)
        assert len(photo['rows'])==photo['observations'] and photo['unique_pictures']==len({r['sha256'] for r in photo['rows']})
        assert len(photo['synthetic'])==12 and len(photo['formats'])==5
        optics[host]={k:photo[k] for k in ('observations','unique_pictures')}
        timing=load(root,host+'-timing.json.gz')
        perf[host]=timing['metrics']
        # Recompute the admission metric from original per-picture thread timings.
        for name,runs in timing['samples'].items():
            assert len(runs)==5
            wanted=[]
            prev=None
            for row in photo['rows']:
                current=(row['group'],row['sha256'])
                if current!=prev:
                    wanted.append([row['group'],row['frame'],row['sha256'],prev is None or prev[0]!=current[0]])
                prev=current
            for run in runs: assert [r[:4] for r in run]==wanted
            values=[r[-1] for run in runs for r in run if (r[0]=='opening' or r[0].startswith('practice-')) and not r[3]]
            metric=perf[host]['sequential'][name]
            assert max(values)>0 and min(values)>0 and (median(values),sum(values),len(values))==(metric['median_ns'],metric['total_ns'],metric['measurements'])
        metric=perf[host]['sequential']
        cpu_ok &= all(metric['candidate'][k]<=.85*metric['reference'][k] for k in ('total_ns','median_ns'))
    assert host_optics[0]==host_optics[1]
    receipt=dict(optics=optics,cpu_pass=cpu_ok,reader=perf,selected_at_start=ref,candidate=trial)
    if not all((root/n).exists() for n in ('old-live.json.gz','new-live.json.gz','mac-circuit.json.gz','linux-circuit.json.gz')):
        return dict(receipt,qualified=False,stage='live qualification pending' if cpu_ok else 'cpu gate failed')
    circuits={}
    circuit_ok=True
    for host in ('mac','linux'):
        c=load(root,host+'-circuit.json.gz')
        assert c['notebook']==trial and set(c['games'])=={'off_line','blarglike','cavebots','asteroid_capitalist'}
        circuits[host]={}
        for g, value in c['games'].items():
            r=value['receipt']; turns=value['turns']
            frames=[t['frame'] for t in turns]
            assert frames==sorted(set(frames)) and r['steps']==len(turns)
            assert not any(r[k] for k in ('agent_errors','refused','dropped','wall_capped_s')) and r['game_s']==30
            missing=sorted(set(range(4,600,4))-set(frames))
            assert missing==value['missing'] and r['gateway_row'] in c['parquet']
            circuits[host][g]=dict(steps=len(turns),missing=missing,score=(r.get('practice_score') or {}).get('value'))
            circuit_ok &= frames==list(range(4,600,4))
    walks=[load(root,n+'-live.json.gz') for n in ('old','new')]
    assert [r['notebook'] for r in walks]==[ref,trial]
    old,new=[r['games']['blarglike'] for r in walks]
    assert old['receipt']['seed']==new['receipt']['seed']
    assert old['receipt']['opening_layout']==new['receipt']['opening_layout']
    assert all(v['receipt']['practice_date']==v['receipt']['opening_layout']['pictured_date']=='2026-05-12' for v in (old,new))
    assert all(v['receipt']['game_s']==120 and not any(v['receipt'][k] for k in ('agent_errors','refused','dropped','wall_capped_s')) for v in (old,new))
    maps=[{r['frame']:r for r in v['turns']} for v in (old,new)]
    assert all(len(m)==len(v['turns']) for m,v in zip(maps,(old,new)))
    frames=sorted(set(maps[0])&set(maps[1]))
    same=lambda key:sum(maps[0][f][key]==maps[1][f][key] for f in frames)
    scores=[v['receipt']['practice_score'] for v in (old,new)]
    game_cpu=[sum(t['cpu_ns'] for t in v['turns']) for v in (old,new)]
    matched=dict(expected=599,common=len(frames),identical_pictures=same('sha256'),identical_moves=same('action'),
                 identical_hud=same('hud'),scores=[s['value'] for s in scores],peak_pictures=[s['picture'] for s in scores],
                 missing=[v['missing'] for v in (old,new)],agent_total_cpu_ns=game_cpu,seed=old['receipt']['seed'])
    longer_ok=(frames==list(range(4,2400,4)) and matched['identical_pictures']==matched['identical_moves']==matched['identical_hud']==599
               and scores[0]==scores[1])
    return dict(receipt,circuits=circuits,matched=matched,qualified=bool(cpu_ok and circuit_ok and longer_ok),stage='live qualification finished')

if __name__=='__main__':
    print(json.dumps(evaluate(Path(sys.argv[1])),indent=2))
