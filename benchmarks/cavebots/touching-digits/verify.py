"""Reproduce the four trial outcomes, compare each to its parent and check the source pictures."""
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path
from zipfile import ZipFile

from PIL import Image
from check import Regions, accepted, analyze, check, csv_text, summary
from decoder import cave_number
from pixels import cave_ink, cave_number as old_number

HERE = Path(__file__).resolve().parent
PARENTS = {'base':'before', 'split':'before', 'confirm':'confirm', 'digit':'digit'}


def read(path):
    return json.loads(path.read_text())


def rows(folder):
    with gzip.open(folder/'observations.jsonl.gz','rt') as f:
        return [json.loads(line) for line in f]


def compare(new, old):
    assert len(new)==len(old) and all(a['frame']==b['frame'] for a,b in zip(new,old))
    first_input = first_picture = None
    for a,b in zip(new,old):
        if first_picture is None and a['hash']!=b['hash']:
            first_picture=a['frame']
        if first_input is None and (a['tool'],a['params'])!=(b['tool'],b['params']):
            first_input=dict(frame=a['frame'],same_picture=a['hash']==b['hash'],
                             previous=[b['tool'],b['params']],current=[a['tool'],a['params']])
    return dict(input=first_input,picture=first_picture)


def result():
    frozen=read(HERE/'notebooks.json')
    output={}
    for name,parent in PARENTS.items():
        folder=HERE/name
        older=HERE.parent/'refills'/parent
        report=read(folder/'summary.json')
        parent_report=read(older/'summary.json')
        assert report['source']==frozen[name]['source'] and report['notebook']==frozen[name]['notebook']
        assert parent_report['source']==frozen[name]['parent_source']
        current=rows(folder)
        previous=rows(older)
        assert current[0]['hash']==previous[0]['hash'] and report['seed']==parent_report['seed']==frozen['seed']
        assert report['seconds']==parent_report['seconds']==600 and current[-1]['seconds']==599.8
        delta=compare(current,previous)
        if name=='base':
            assert delta==dict(input=None,picture=None)
        end=max(r['frame'] for r in previous if r['tool']!='skip')
        controls=[r['frame'] for r in current if r['frame']>end and r['tool']!='skip']
        with (folder/'clicks.csv').open() as f:
            digs=[r for r in csv.DictReader(f) if r['outcome']=='excavated']
        same_play_recovery=[]
        if name=='base':
            with (older/'clicks.csv').open() as f:
                old_clicks={int(r['click_frame']):r for r in csv.DictReader(f)}
            for r in digs:
                frame=int(r['click_frame'])
                old=old_clicks[frame]
                if old['outcome']!='excavated':
                    same_play_recovery.append(dict(frame=frame,pictured=int(r['first_confirmed']),was=old['outcome']))
        verified=[dict(kind='dig',frame=int(r['click_frame']),pictured=int(r['first_confirmed']),
                       point=[int(r['x']),int(r['y'])]) for r in digs if int(r['click_frame'])>end]
        verified.extend(dict(kind=b['recipe'],frame=b['frame'],pictured=b['observed'],point=None)
                        for b in report['purchases'] if b['frame']>end)
        verified.sort(key=lambda r:r['frame'])
        receipt=read(folder/'practice.json')
        assert len(digs)==report['counts']['outcomes']['excavated']
        output[name]=dict(digs=len(digs),buildings=len(report['purchases']),
                          ambiguous=report['counts']['outcomes'].get('ambiguous',0),
                          previous_digs=parent_report['counts']['outcomes']['excavated'],
                          previous_buildings=len(parent_report['purchases']),same_play_recovery=same_play_recovery,
                          first_difference=delta,previous_last_input=end,
                          last_input=max(r['frame'] for r in current if r['tool']!='skip'),
                          further_controls=len(controls),further_digs=sum(v['kind']=='dig' for v in verified),
                          further_buildings=sum(v['kind']!='dig' for v in verified),first_further_outcome=next(iter(verified),None),
                          first_further_purchase=next((b for b in report['purchases'] if b['frame']>end),None),
                          practice_score=receipt['practice_score'],raw_score=receipt['raw_score'],
                          observations=len(current),errors=report['errors'],
                          complete=[r['frame'] for r in current]==list(range(4,12000,4)) and not any(report['errors'].values()))
    baseline=output['base']
    assert baseline['complete']
    eligible=[n for n,r in output.items() if n!='base' and r['complete'] and r['first_further_outcome']
              and r['digs']>baseline['digs'] and r['buildings']>=baseline['buildings']]
    # Dict order breaks a tie in favour of the smaller policy change.
    selected=max(eligible,key=lambda n:(output[n]['digs'],output[n]['buildings']),default='base')
    return dict(selected=selected,eligible=eligible,runs=output)


def frames_for(report):
    frames={11996}
    for event in report['same_play_recovery']:
        frames.update((event['frame'],event['pictured']-4,event['pictured']))
    delta=report['first_difference']['input']
    if delta:
        frames.update((delta['frame'],delta['frame']+4))
    event=report['first_further_outcome']
    if event:
        frames.update((event['frame'],event['pictured']))
        if event['kind']=='dig':
            frames.add(event['pictured']-4)
    purchase=report['first_further_purchase']
    if purchase:
        frames.update((purchase['frame'],purchase['observed']))
    return sorted(frames)


def normalized(path):
    with Image.open(path) as image:
        assert image.size==(1600,900)
        image.draft('RGB',(480,270))
        return image.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)


def verify_witness(name, report):
    folder=HERE/name
    by_frame={r['frame']:r for r in rows(folder)}
    proof=read(folder/'witness.json')
    assert [p['frame'] for p in proof]==frames_for(report)
    with ZipFile(folder/'regions.zip') as archive:
        region=Regions(archive)
        for p in proof:
            r=by_frame[p['frame']]
            assert r['hash']==p['hash']
            path=HERE/'pictures'/(p['hash']+'.jpg')
            assert sha256(path.read_bytes()).hexdigest()==p['hash']
            image=normalized(path)
            strip=image.crop((749,498,829,526))
            ink=cave_ink(strip)
            assert (old_number(ink,0),cave_number(ink,0))==(p['old_stone'],p['new_stone'])
            purchase=report['first_further_purchase']
            if purchase and r['frame']==purchase['frame']:
                assert r['tool']=='press_key' and r['params']=={'key':'q'}
                offer=r['offer_pixels']
                for field,left in [('energy',123),('iron',416),('stone',749)]:
                    data=image.crop((left,498,left+80,526)).tobytes()
                    assert sha256(data).hexdigest()==offer[field]
                assert p['new_stone']==purchase['stone']
            if purchase and r['frame']==purchase['observed']:
                assert sha256(strip.tobytes()).hexdigest()==r['build_stone']
                assert p['new_stone']==purchase['after']==purchase['stone']-purchase['cost']
            event=report['first_further_outcome']
            if not event or event['kind']!='dig' or p['frame'] not in (event['frame'],event['pictured']-4,event['pictured']):
                continue
            x,y=event['point']
            tile,hud,_=r['regions'][f'{x},{y}']
            assert sha256(image.crop((x-6,y-6,x+7,y+7)).tobytes()).hexdigest()==tile
            assert sha256(strip.tobytes()).hexdigest()==hud
            click=by_frame[event['frame']]['issued']
            kind,votes=region.tile(tile)
            if p['frame']==event['frame']:
                assert click['kind']==kind and click['stone']==p['new_stone']
            else:
                assert kind!=click['kind'] and votes.count(click['kind'])<3
                assert p['new_stone']>click['stone']
                assert p['frame']-event['frame']<=112
        if event:
            for f in range(event['frame']+4,event['pictured']+1,4):
                assert accepted(by_frame[f-4],by_frame[f])
                assert f==event['pictured'] or by_frame[f]['tool']=='skip'


def coverage_attempt(attempt, repeat):
    folder=HERE/attempt
    trial=read(folder/'summary.json')
    comparison=read(HERE/repeat/'summary.json')
    assert all(trial[k]==comparison[k] for k in ('seed','source','notebook','seconds'))
    old,clicks=analyze(folder)
    assert csv_text(clicks)==(folder/'clicks.csv').read_text() and summary(clicks)==trial['counts']
    receipt=read(folder/'practice.json')
    assert receipt['steps']==len(old)==trial['observations']
    assert trial['errors']=={k:receipt[k] for k in trial['errors']}
    full={r['frame']:r for r in rows(HERE/repeat)}
    missing=sorted(set(full)-{r['frame'] for r in old})
    assert missing and missing==trial['missing_frames']
    same_picture=sum(r['hash']==full[r['frame']]['hash'] for r in old)
    same_control=sum((r['tool'],r['params'])==(full[r['frame']]['tool'],full[r['frame']]['params']) for r in old)
    return dict(attempt_frames=len(old),repeat_frames=len(full),missed=missing,matching_pictures=same_picture,
                matching_controls=same_control,errors=trial['errors'],digs=trial['counts']['outcomes']['excavated'],
                buildings=len(trial['purchases']))


def coverage():
    return {name:coverage_attempt(attempt,name) for name,attempt in [('base','coverage-attempt'),('digit','digit-coverage-attempt')]}


def integration(selected):
    circuit=HERE/'four-game'
    report=read(circuit/'summary.json')
    installed=read(HERE/'installation.json')
    assert installed['selected']==selected and installed['source']==report['source'] and installed['notebook']==report['notebook']
    assert installed['tests_passed']>0 and installed['four_game_observations']==[e['steps'] for e in report['episodes']]
    assert report['source']==read(HERE/selected/'summary.json')['source']
    assert report['notebook']==read(HERE/selected/'summary.json')['notebook']
    assert {e['game'] for e in report['episodes']}=={'asteroid_capitalist','off_line','cavebots','blarglike'}
    for e in report['episodes']:
        with (circuit/e['game']/'frames.csv').open() as f:
            trace=list(csv.DictReader(f))
        assert [int(r['frame']) for r in trace]==list(range(4,480,4))
        assert e['seconds']==24 and len(trace)==e['steps']==119 and not any(e['errors'].values())
        assert sha256((circuit/e['game']/'last-hud.jpg').read_bytes()).hexdigest()==trace[-1]['sha256']


def verify_illustration(report):
    eligible=[r for r in report['runs'].values() if (r['first_further_outcome'] or {}).get('kind')=='dig']
    if not eligible:
        return
    spec=read(HERE/'illustration.json')
    event=report['runs'][spec['run']]['first_further_outcome']
    assert event['kind']=='dig' and spec['point']==event['point']
    assert spec['frames']==[event['frame'],event['pictured']-4,event['pictured']]
    trace={r['frame']:r['hash'] for r in rows(HERE/spec['run'])}
    assert [trace[f] for f in spec['frames']]==spec['hashes']
    with Image.open(HERE/'resumed-dig.png') as figure:
        for i,digest in enumerate(spec['hashes']):
            left=20+330*i
            with Image.open(HERE/'pictures'/(digest+'.jpg')) as original:
                for key,top in [('tile',164),('stone',256)]:
                    crop=original.crop(spec['boxes'][key])
                    shown=figure.crop((left,top,left+crop.width,top+crop.height))
                    assert crop.tobytes()==shown.tobytes()


if __name__=='__main__':
    for name in PARENTS:
        check(HERE/name)
    computed=result()
    assert computed==read(HERE/'results.json')
    for name,report in computed['runs'].items():
        verify_witness(name,report)
    assert coverage()==read(HERE/'coverage.json')
    verify_illustration(computed)
    integration(computed['selected'])
    print('Selected',computed['selected'])
