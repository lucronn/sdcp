"""Verify the practice journals and replay each corrected tile from its original pictures."""
from collections import defaultdict
from functools import lru_cache
from hashlib import sha256
from importlib.util import module_from_spec, spec_from_file_location
import gzip
import json
from pathlib import Path
from statistics import median, quantiles
import sys

from PIL import Image, ImageChops
from terrain import MazeTerrain

HERE = Path(__file__).resolve().parent
OLD = HERE.parent/'maze-adjacent-batteries'
sys.path.insert(0,str(HERE.parent/'maze-exits'))
from maze_pixels import read_picture


def load(path):
    return json.loads(path.read_bytes())


def packed(p):
    return json.loads(gzip.decompress(p.read_bytes()))


@lru_cache(maxsize=64)
def picture(digest):
    name = digest + '.jpg'
    entry = HERE/'pictures'/name
    if not entry.is_file():
        entry = OLD/'pictures'/name
    assert sha256(entry.read_bytes()).hexdigest() == digest
    raw, hud = read_picture(entry)
    with Image.open(entry) as im:
        w,h = im.size
        side = min(w/30,h/22)
        left,top = (w-side*30)/2,(h-side*20)/2
        board = im.convert('RGB').resize((720,480),Image.Resampling.BILINEAR,
                                         box=(left,top,left+30*side,top+20*side))
    return raw,hud,((w,h),board)


def region(board,index):
    x,y = (index%30)*24,(index//30)*24
    return board.crop((x,y,x+24,y+24))


def replay_window(rows, index, corrected_frames, original=False, reader=MazeTerrain):
    state = reader()
    observed = []
    raw_frames, clean = {},{}
    g = rows[0]['grid_frames']
    assert all(b['frame']-a['frame']==g for a,b in zip(rows,rows[1:]))
    for r in rows:
        raw,hud,view = picture(r['image_sha256'])
        assert hud == r['hud'] and raw == (r['maze_tiles'] if original else r['raw'])
        cells = list(raw)
        result = state.resolve(view,cells,hud,r['frame'],g,r['previous'])
        assert ''.join(cells) == raw
        diffs = [j for j,(a,b) in enumerate(zip(cells,result,strict=True)) if a!=b]
        if diffs:
            assert diffs == [index] and raw[index]=='#' and result[index]=='.'
            assert original or state.changes == r['corrections']
            observed.append(r['frame'])
        raw_frames[r['frame']] = raw[index]
        clean[r['frame']] = region(view[1],index).tobytes()
    assert observed == corrected_frames
    first,last = observed[0],observed[-1]
    after = next((f for f in raw_frames if f>last and raw_frames[f]=='.'),None)
    assert after is not None and raw_frames[first-g]==raw_frames[first-2*g]=='.'
    before = [f for f in raw_frames if f<first and raw_frames[f]=='.' and clean[f]==clean[after]]
    assert before, 'The restored whole tile did not match an earlier floor picture'
    return dict(tile=index,first=first,last=last,restored=after,
                identical_before=before[-1] if before else None,corrected_turns=len(observed))


def archived(reader=MazeTerrain):
    out = {}
    for name,first,start,after in [('march-selected',1276,1288,1296),('march-trial',1216,1224,1232)]:
        rows = [r for r in packed(OLD/(name+'.json.gz'))['decisions'] if first<=r['frame']<=after]
        out[name]=replay_window(rows,428,[start,start+4],True,reader)
    return out


def pickup_receipts(reader_type=MazeTerrain):
    sys.path.insert(0,str(OLD))
    spec=spec_from_file_location('adjacent_receipts',OLD/'check.py')
    prior=module_from_spec(spec)
    spec.loader.exec_module(prior)
    known=load(OLD/'results.json')['pairs']
    results=[]
    for month in ('march','june'):
        run=packed(OLD/(month+'-trial.json.gz'))
        raw=run['decisions']
        revised=[dict(row) for row in raw]
        if month=='march':
            reader=reader_type()
            for row in revised:
                if 1216<=row['frame']<=1232:
                    board,hud,view=picture(row['image_sha256'])
                    row['maze_tiles']=''.join(reader.resolve(view,list(board),hud,row['frame'],row['grid_frames'],row['previous']))
        for item in known[month]['trial']['changes']:
            i=next(i for i,row in enumerate(raw) if row['frame']==item['frame'])
            dest=dict(prior.neighbors(raw[i]['maze_tiles'].index('@')))[item['battery_move']]
            before=prior.actual_pickup(raw,i,{'dest':dest})
            after=prior.actual_pickup(revised,i,{'dest':dest})
            assert before==item['arrival'] and after is not None
            end=next(row for row in raw if row['frame']==after)
            results.append(dict(month=month,issued=item['frame'],prior_arrival=before,arrival=after,
                                charge_before=raw[i]['hud']['battery'],charge_after=end['hud']['battery']))
    assert sum(r['prior_arrival'] is not None for r in results)==2 and len(results)==3
    return results


def examine(name,trial,identity,folder=HERE,reader=MazeTerrain):
    run = packed(folder/(name+'.json.gz'))
    receipt = run['receipt']
    which = 'candidate' if trial else 'selected'
    assert receipt['notebook_sha256']==identity[which] and receipt['source_sha256']==identity[which+'_agent']
    assert receipt['game_s']==120 and receipt['wall_capped_s'] is None
    assert not any(receipt[k] for k in ('agent_errors','refused','dropped'))
    assert receipt['gateway_row']=={'game_id':'blarglike','score':0.0} and run['parquet']==[receipt['gateway_row']]
    rows=run['turns']
    frames=[r['frame'] for r in rows]
    wanted=list(range(4,2400,4))
    assert len(rows)==receipt['steps'] and sorted(set(frames))==frames and set(frames)<=set(wanted)
    by={r['frame']:r for r in rows}
    problems=[]
    for a,b in zip(rows,rows[1:]):
        g=b['grid_frames']
        assert b['seconds']==b['frame']/20 and g==4
        ack=b['previous'] or {}
        if b['frame']-a['frame']==g and (ack.get('frame')!=b['frame'] or ack.get('tool')!=a['tool']
                or ack.get('ok') is not True or any(ack.get(k) for k in ('error','notice','replaced','dropped'))):
            problems.append(b['frame'])
    assert not problems
    events=defaultdict(list)
    actual=[]
    walls=0
    resources=sum(sum(r['raw'].count(c) for c in 'bf') for r in rows if r['eligible'])
    transitions=[(a,b) for a,b in zip(rows,rows[1:]) if a['eligible'] and b['eligible']
                 and a['hud']['floor']!=b['hud']['floor']]
    assert transitions and all(not b['corrections'] for _,b in transitions)
    for r in transitions[0]:
        raw,hud,_=picture(r['image_sha256'])
        assert (raw,hud)==(r['raw'],r['hud'])
    for r in rows:
        assert len(r['image_sha256'])==64 and len(r['raw'])==600 and set(r['raw'])<=set('#.bf@>')
        walls+=r['raw'].count('#') if r['eligible'] else 0
        for c in r['corrections']:
            assert c['raw']==r['raw'][c['index']]=='#' and c['value']=='.' and r['eligible']
            events[c['reference_frame'],c['index']].append(r['frame'])
        if trial and r['corrections']:
            actual.append(dict(frame=r['frame'],changes=r['corrections'],action=[r['tool'],r['params']]))
    assert actual==run['participant']
    windows=[]
    for (ref,index),covered in events.items():
        g=by[ref]['grid_frames']
        window=[by[f] for f in range(ref-4*g,covered[-1]+3*g,g)]
        assert len({(r['hud']['floor'],r['raw'].index('>')) for r in window})==1
        windows.append(replay_window(window,index,covered,reader=reader))
    p=receipt['practice_score']['picture']
    assert p['sha256']==by[p['frame']]['image_sha256'] and p['score']==max((r['hud'] or {}).get('score',0) for r in rows)
    assert picture(p['sha256'])[1]=={k:p[k] for k in ('score','floor','battery','nutrients')}
    us=[r['resolver_ns']/1000 for r in rows]
    return dict(peak=p['score'],floor=p['floor'],food=p['nutrients'],decisions=len(rows),
                missing=sorted(set(wanted)-set(frames)),receipt_errors=problems,eligible=sum(r['eligible'] for r in rows),
                raw_walls=walls,visible_resource_readings=resources,floor_transitions=len(transitions),
                corrected=sum(map(len,events.values())),episodes=windows,
                agent_corrections=len(actual),offline_resolver_median_us=round(median(us),1),
                offline_resolver_p95_us=round(quantiles(us,n=100)[94],1))


def verify():
    identity=load(HERE/'identity.json')
    assert (HERE/'terrain.py').read_text().split('class MazeTerrain:',1)[1].rstrip() in (
           (HERE/'reader.patch').read_text().replace('\n+','\n'))
    results={}
    for day in ('march','june'):
        control,trial=[packed(HERE/(day+'-'+n+'.json.gz')) for n in ('selected','trial')]
        assert control['receipt']['seed']==trial['receipt']['seed']
        assert control['receipt']['practice_date']==trial['receipt']['practice_date']==(
            '2026-03-11' if day=='march' else '2026-06-21')
        assert control['receipt']['opening_layout']==trial['receipt']['opening_layout']
        both={}
        for label in ('selected','trial'):
            both[label]=examine(day+'-'+label,label=='trial',identity)
        a={r['frame']:r for r in control['turns']}
        b={r['frame']:r for r in trial['turns']}
        pairs=[(a[f],b[f]) for f in sorted(a.keys() & b.keys())]
        both['matched_frames']=len(pairs)
        both['same_images']=sum(x['image_sha256']==y['image_sha256'] for x,y in pairs)
        both['same_moves']=sum((x['tool'],x['params'])==(y['tool'],y['params']) for x,y in pairs)
        first=next(((x,y) for x,y in pairs if (x['image_sha256'],x['tool'],x['params'])!=(y['image_sha256'],y['tool'],y['params'])),None)
        both['first_difference']=None
        if first:
            x,y=first
            next_floor=x['hud']['floor']+1
            both['first_difference']=dict(frame=x['frame'],seconds=x['seconds'],same_image=x['image_sha256']==y['image_sha256'],
                                          selected=[x['tool'],x['params']],trial=[y['tool'],y['params']],
                                          next_floor=next_floor,first_seen_s=[
                                              next((t['seconds'] for t in arm['turns'] if t['frame']>x['frame'] and
                                                    (t['hud'] or {}).get('floor')==next_floor),None) for arm in (control,trial)])
        both['peak_times_s']=[arm['receipt']['practice_score']['picture']['seconds'] for arm in (control,trial)]
        results[day]=both
    return dict(archived=archived(),archived_pickups=pickup_receipts(),games=results,
                qualified=results['march']['trial']['agent_corrections']>0 and
                          all(pair['trial']['peak']>=pair['selected']['peak'] for pair in results.values()))


if __name__=='__main__':
    print(json.dumps(verify(),indent=2))
