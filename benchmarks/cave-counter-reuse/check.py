"""Recalculate equal-pixel matches, actions and CPU savings from the retained evidence."""
import gzip
from hashlib import sha256
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from zipfile import ZipFile

from PIL import Image

ROOT=Path(__file__).resolve().parent
# The earlier public counter study includes the original digit samples.
sys.path.insert(0,str(ROOT.parent/'cavebots/touching-digits'))
from decoder import cave_number
from pixels import cave_ink


def read(path):
    raw=path.read_bytes()
    return json.loads(gzip.decompress(raw) if path.suffix=='.gz' else raw)


def stats_us(ns):
    values=sorted(ns)
    return dict(median=round(median(values)/1000,2),p95=round(values[ceil(.95*len(values))-1]/1000,2))


def check_host(host):
    folder=ROOT/host
    pictures=read(folder/'pixels.json.gz')
    calls=read(folder/'calls.json.gz')
    results={}
    with ZipFile(folder/'bands.zip') as archive:
        for name in archive.namelist():
            raw=archive.read(name)
            assert sha256(raw).hexdigest()==name and len(raw)==64_800
            # Fill the rest of a full image with black. The two halo rows in
            # the strip cover every input sample of these 28 resized rows.
            full=Image.new('RGB',(800,450))
            full.paste(Image.frombytes('RGB',(800,27),raw),(0,414))
            dense=full.resize((960,540),Image.Resampling.BILINEAR)
            ink=cave_ink(dense.crop((0,498,960,526)))
            labels=[ink.crop((x,0,x+62,28)).histogram()[255] for x in (14,337,656)]
            balance=[cave_number(ink,x,corrected=False) for x in (123,416,749)] if min(labels)>=90 else None
            results[name]=(sha256(ink.tobytes()).hexdigest(),labels,balance)
    assert set(results)=={r['source'] for r in pictures}
    previous=None
    last_read=None
    same_pixels_different_picture=0
    actions=calls['actions']
    assert len(pictures)==len(actions)=={'mac':559,'linux':209}[host]
    for p,action in zip(pictures,actions,strict=True):
        assert (p['frame'],p['jpeg'])==(action['frame'],action['jpeg'])
        assert results[p['source']]==(p['ink'],p['labels'],p['base'])
        assert p['base']==p['trial'] and action['base']==action['trial']
        if action['hit']:
            assert action['read'] and last_read==p['source']
        if action['read']:
            last_read=p['source']
        equal=previous is not None and p['source']==previous['source']
        assert p['reused']==equal
        if equal and p['jpeg']!=previous['jpeg']:same_pixels_different_picture+=1
        previous=p
    pairs=calls['thread_cpu_ns']
    assert calls['balances']=={'read':sum(a['read'] for a in actions),'hit':sum(a['hit'] for a in actions)}
    assert len(pairs)==5 and all(len(pair)==2 and all(len(ns)==len(actions) and min(ns)>0 for ns in pair) for pair in pairs)
    sums=[[sum(times) for times in pair] for pair in pairs]
    old,new=map(sum,zip(*sums))
    faster=sum(b<a for a,b in sums)
    passed=new <= old*.95 and faster>=4
    groups={}
    for name,indices in [('matched_strip',[i for i,a in enumerate(actions) if a['hit']]),
                         ('fresh_read',[i for i,a in enumerate(actions) if a['read'] and not a['hit']]),
                         ('no_balance_read',[i for i,a in enumerate(actions) if not a['read']])]:
        if indices:
            groups[name]=[stats_us([pair[arm][i] for pair in pairs for i in indices]) for arm in (0,1)]
    return dict(pictures=len(pictures),distinct_strips=len(results),matching_strips=sum(p['reused'] for p in pictures),
                matching_strip_different_jpeg=same_pixels_different_picture,
                matching_moves=len(actions),historical_moves_reproduced=sum(a['archived']==a['base'] for a in actions),
                policy_balance_reads=calls['balances'],total_callback_cpu_ms=[round(old/1e6,3),round(new/1e6,3)],
                cpu_reduction_pct=round(100*(old-new)/old,2),rounds_faster=faster,
                round_totals_ms=[[round(v/1e6,3) for v in pair] for pair in sums],
                callback_us=[stats_us([n for pair in pairs for n in pair[arm]]) for arm in (0,1)],
                grouped_callback_us=groups,cpu_gate=passed)


def practice(host, frozen):
    cave={}
    episodes={}
    for label,arm in (('control','base'),('circuit','trial')):
        run=read(ROOT/host/(label+'.json.gz'))
        raw=run['server']
        offset=0
        games=[e['practice']['game'] for e in run['episodes']]
        assert games==(['cavebots'] if label=='control' else ['cavebots','blarglike','off_line','asteroid_capitalist'])
        for sample in run['episodes']:
            rows,j=sample['turns'],sample['decisions']
            r=sample['practice'];game=r['game']
            assert r['game_s']==30 and r['wall_capped_s'] is None and not any(r[k] for k in ('refused','agent_errors','dropped'))
            assert (r['notebook_sha256'],r['source_sha256'])==(frozen[arm]['notebook'],frozen[arm]['source'])
            assert len(j)==len(rows)==r['steps']==r['decision_timing']['paired_calls']==sample['cadence']['replies']
            frames=[row['frame'] for row in rows]
            assert frames==sorted(set(frames)) and set(frames)<=set(range(4,600,4))
            for i,(row,t) in enumerate(zip(rows,j,strict=True)):
                assert row['seconds']==t['seconds'] and row['frame']==t['frame'] and t['ok'] is True
                assert t==dict(raw[offset+i],relay_ms=row['relay_ms'])
                assert 0<=t['agent_wall_ns']<=round(1e6*row['relay_ms'])+500 and t['agent_thread_cpu_ns']>=0
            offset+=len(j)
            if game=='cavebots':cave[label]=(rows,j)
            episodes[label+'/'+game]=dict(steps=len(rows),missing_grid=sorted(set(range(4,600,4))-set(frames)),
                                         gateway_reading=r['gateway_reading'])
        assert len(raw)==offset
    a={x['frame']:x for x in cave['control'][0]};b={x['frame']:x for x in cave['circuit'][0]}
    common=sorted(a.keys() & b.keys());same=[f for f in common if a[f]['image_sha256']==b[f]['image_sha256']]
    matching=sum((a[f]['tool'],a[f]['params'])==(b[f]['tool'],b[f]['params']) for f in same)
    pair=dict(common_frames=len(common),same_picture=len(same),same_move_on_same_picture=matching,
              same_move_all_shared=sum((a[f]['tool'],a[f]['params'])==(b[f]['tool'],b[f]['params']) for f in common),
              total_agent_cpu_ms=[round(sum(j['agent_thread_cpu_ns'] for j in cave[k][1])/1e6,3) for k in ('control','circuit')],
              median_agent_wall_ms=[round(median(j['agent_wall_ns'] for j in cave[k][1])/1e6,3) for k in ('control','circuit')],
              median_relay_ms=[round(median(j['relay_ms'] for j in cave[k][1]),3) for k in ('control','circuit')])
    return dict(episodes=episodes,cave_comparison=pair,
                practice_gate=len(common)==149 and bool(same) and matching==len(same))


def decision():
    from iron_audit import verify as verify_iron
    from verify_example import verify_example
    frozen=read(ROOT/'frozen.json')
    hosts={host:check_host(host) for host in ('mac','linux')}
    games={host:practice(host,frozen) for host in hosts}
    won=all(item['cpu_gate'] for item in hosts.values()) and all(item['practice_gate'] for item in games.values())
    example=verify_example(ROOT,read(ROOT/'mac/calls.json.gz')['actions'],read(ROOT/'mac/pixels.json.gz'))
    return dict(replay=hosts,practice=games,example=example,pictured_iron=verify_iron(ROOT),selected='trial' if won else 'base',
                selected_notebook=frozen['trial' if won else 'base']['notebook'])


if __name__=='__main__':
    print(json.dumps(decision(),indent=2))
