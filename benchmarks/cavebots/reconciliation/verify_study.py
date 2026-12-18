"""Reproduce the four corrected digs, the separate Linux readings and the notebook decision."""
import csv
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image
from check import accepted, check as check_run, tooltip
from pixels import cave_ink, cave_number

HERE=Path(__file__).resolve().parent
POLICIES=('before','candidate','corrected')


def read_json(name):
    return json.loads((HERE/name).read_text())


def observations(name):
    with gzip.open(HERE/name/'observations.jsonl.gz','rt') as stream:
        return [json.loads(line) for line in stream]


def clicks(name):
    with (HERE/name/'clicks.csv').open() as f:
        return {int(r['click_frame']):r for r in csv.DictReader(f)}


def originals():
    events=clicks('historical-mac')
    rows={r['frame']:r for r in observations('historical-mac')}
    frames=read_json('originals/frames.json')
    assert len(frames)==12 and len({r['click'] for r in frames})==4
    for r in frames:
        frame=r['frame']
        path=HERE/'originals'/f'{frame}.jpg'
        assert sha256(path.read_bytes()).hexdigest()==r['source_sha256']==rows[frame]['hash']
        event=events[r['click']]
        assert event['original']=='unverified' and event['outcome']=='excavated'
        assert r['point']==[int(event['x']),int(event['y'])]
        x,y=r['point']
        with Image.open(path) as jpg:
            assert jpg.size==(1600,900)
            jpg.draft('RGB',(480,270))
            image=jpg.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
        hud=image.crop((749,498,829,526))
        patches=[image.crop((x-6,y-6,x+7,y+7)),hud,image.crop((x+6,y+31,x+144,y+47))]
        assert [sha256(p.tobytes()).hexdigest() for p in patches]==rows[frame]['regions'][f'{x},{y}']
        ink=cave_ink(hud)
        assert cave_number(ink,0,corrected=False)==r['legacy']
        assert cave_number(ink,0)==r['stone']==int(re.fullmatch(r'Stone:\s*(\d+)',r['vision_text']).group(1))
        if frame!=r['click']:
            assert frame in map(int,event['joint_change'].split())
            assert frame in (int(event['first_confirmed'])-4,int(event['first_confirmed']))
            assert r['stone']>int(event['stone']) and r['legacy']<r['stone']
    misses=[]
    for r in read_json('digit-check/labels.json'):
        source=HERE/'digit-check'/'sources'/(r['source_sha256']+'.jpg')
        assert sha256(source.read_bytes()).hexdigest()==r['source_sha256']
        with Image.open(source) as full:
            high=full.crop(r['box'])
        with Image.open(source) as jpg:
            jpg.draft('RGB',(480,270))
            image=jpg.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
        left={'energy':123,'iron':416,'stone':749}[r['resource']]
        with Image.open(HERE/'digit-check'/f"{r['id']:03}-read.png") as small:
            assert image.crop((left,498,left+80,526)).tobytes()==small.tobytes()
            ink=cave_ink(small)
        assert cave_number(ink,0,corrected=False)==r['old']
        assert cave_number(ink,0)==r['corrected']
        with Image.open(HERE/'digit-check'/f"{r['id']:03}-original.png") as large:
            x,y,x1,y1=r['box']
            assert large.size==(x1-x,y1-y)
            assert high.tobytes()==large.tobytes()
        if r['label']!=r['corrected']:
            misses.append((r['resource'],r['label'],r['corrected']))
        assert r['old']==r['corrected']
    assert misses==[('iron',9,8),('iron',28,20)]
    print('12 original pictures and independent stone readings matched. Linux labels: 14/16, both versions.')


def difference(left,right):
    for a,b in zip(left,right,strict=True):
        assert a['frame']==b['frame']
        if (a['tool'],a['params'])!=(b['tool'],b['params']):
            return dict(frame=a['frame'],same_picture=a['hash']==b['hash'],
                        before=[a['tool'],a['params']],after=[b['tool'],b['params']])
        assert a['hash']==b['hash']
    return None


def comparison_pictures(rows, reports):
    baseline={r['frame']:r for r in rows['before']}
    trial={r['frame']:r for r in rows['candidate']}
    for item in read_json('comparison-pictures/frames.json'):
        f=item['frame']
        raw=(HERE/'comparison-pictures'/f'{f}.jpg').read_bytes()
        assert sha256(raw).hexdigest()==item['source']==baseline[f]['hash']
        assert [item['tool'],item['params']]==[baseline[f]['tool'],baseline[f]['params']]
        if f in (80,96,100):
            assert trial[f]['hash']==baseline[f]['hash']
    before_click=clicks('before')[80]
    after_click=clicks('candidate')[80]
    assert before_click['joint_change']=='96' and before_click['next_input']=='96'
    assert after_click['joint_change']=='96 100' and after_click['first_confirmed']=='100'
    first_build=[b for b in reports['before']['purchases'] if b['frame']==3952]
    assert first_build==[dict(frame=3952,observed=3960,recipe='smelter',stone=18,after=13,cost=5)]
    assert 3952 not in [b['frame'] for b in reports['before']['legacy_purchases']]
    changed={r['frame']:r for r in rows['corrected']}
    for item in read_json('changed-counter/frames.json'):
        f=item['frame']
        with Image.open(HERE/'changed-counter'/f'{f}.jpg') as jpg:
            jpg.draft('RGB',(480,270))
            normalized=jpg.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
        assert sha256((HERE/'changed-counter'/f'{f}.jpg').read_bytes()).hexdigest()==item['source']==changed[f]['hash']==trial[f]['hash']
        hud=cave_ink(normalized.crop((0,498,960,526)))
        for field,corrected in [('legacy',False),('corrected',True)]:
            assert [cave_number(hud,x,corrected=corrected) for x in (123,416,749)]==item[field]
        assert item['confirmation_only']==[trial[f]['tool'],trial[f]['params']]
        assert item['combined']==[changed[f]['tool'],changed[f]['params']]
    assert next(r['frame'] for r in rows['candidate'] if r['frame']>=4236 and r['tool']!='skip')==4336
    assert next(r['frame'] for r in rows['corrected'] if r['frame']>=4236 and r['tool']!='skip')==4236


def later_offer():
    rows=observations('candidate')
    trace=read_json('later-offer/frames.json')
    index={r['frame']:i for i,r in enumerate(rows)}
    controller=read_json('later-offer/inspection.json')
    assert controller['source']==read_json('candidate/summary.json')['source']
    assert controller['matched_decisions']==index[controller['last_frame']]+1
    for state in controller['observations']:
        row=rows[index[state['frame']]]
        assert [state['tool'],state['params']]==[row['tool'],row['params']]
    expired=controller['observations'][1]
    assert (expired['frame'],expired['previous_order'],expired['following_order'])==(4940,'inspect site',None)
    assert expired['next_site_inspection']==253>5012/20
    expected={5004:1,5008:1,5012:5,5016:5}
    site={'site':0x8c00008c1030cc7c78fcfcf9fcfce1dcfcc185fcc000fc00000000000000}
    smelter={'smelter':0xf80000e80000ccf878fdfffcfffffe4ffffe0ffffcfffff8fcfff8000000}
    for t in trace:
        f=t['frame']
        i=index[f]
        row=rows[i]
        assert accepted(rows[i-1],row)
        assert [t['tool'],t['params'],t['previous']]==[row['tool'],row['params'],row['previous']]
        path=HERE/'later-offer'/f'{f}.jpg'
        assert sha256(path.read_bytes()).hexdigest()==t['image_sha256']==row['hash']
        with Image.open(path) as jpg:
            jpg.draft('RGB',(480,270))
            image=jpg.convert('RGB').resize((960,540),Image.Resampling.BILINEAR)
        x,y=182,50
        assert tooltip(image.crop((x+6,y+32,x+34,y+47)),site)=='site'
        assert tooltip(image.crop((x+62,y+54,x+90,y+69)),smelter)=='smelter'
        hud=cave_ink(image.crop((0,498,960,526)))
        assert [cave_number(hud,left) for left in (123,416,749)]==[expected[f],64,30]
    assert set(expected)=={t['frame'] for t in trace}
    assert rows[index[5012]]['tool']=='click' and rows[index[5016]]['previous']['tool']=='click'


def select():
    rows={p:observations(p) for p in POLICIES}
    reports={p:read_json(f'{p}/summary.json') for p in POLICIES}
    comparison_pictures(rows,reports)
    later_offer()
    for p in POLICIES:
        assert reports[p]['seconds']==600 and reports[p]['seed']==reports['before']['seed']
        assert rows[p][0]['hash']==rows['before'][0]['hash']
    def digs(p): return reports[p]['counts']['outcomes'].get('excavated',0)
    def builds(p): return len(reports[p]['purchases'])
    def complete(p):
        return ([r['frame'] for r in rows[p]]==list(range(4,12000,4))
                and not any(reports[p]['errors'].values()))
    assert complete('before')
    qualified=[p for p in POLICIES[1:] if complete(p) and digs(p)>digs('before') and builds(p)>=builds('before')]
    trial_difference=difference(rows['candidate'],rows['corrected'])
    ties_to_corrected=(trial_difference is None and any(r['original']=='unverified' and r['outcome']=='excavated'
                                                       for r in clicks('historical-mac').values()))
    winner=max(qualified,key=lambda p:(digs(p),builds(p),p==('corrected' if ties_to_corrected else 'candidate')),default='before')
    return dict(selected=winner,qualified=qualified,first_difference=difference(rows['before'],rows['candidate']),
                trial_difference=trial_difference,runs={p:dict(digs=digs(p),builds=builds(p),complete=complete(p),
                controls=sum(r['tool']!='skip' for r in rows[p])) for p in POLICIES})


def integration(winner):
    receipt=read_json('four-game/summary.json')
    selected=read_json(f'{winner}/summary.json')
    assert (receipt['source'],receipt['notebook'])==(selected['source'],selected['notebook'])
    assert {r['game'] for r in receipt['episodes']}=={'asteroid_capitalist','blarglike','cavebots','off_line'}
    assert len(receipt['episodes'])==4
    for r in receipt['episodes']:
        folder=HERE/'four-game'/r['game']
        with (folder/'frames.csv').open() as f:
            rows=list(csv.DictReader(f))
        assert r['seconds']==24 and r['observations']==len(rows)==119
        assert [int(row['frame']) for row in rows]==list(range(4,480,4))
        assert not any(r['errors'].values())
        assert sha256((folder/'last-hud.jpg').read_bytes()).hexdigest()==r['last_picture']==rows[-1]['sha256']


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--historical',action='store_true',help='Replay the two archived runs and independent digit checks.')
    historical=parser.parse_args().historical
    for name in ('historical-mac','historical-linux'):
        check_run(HERE/name)
    originals()
    if not historical:
        for name in POLICIES:
            check_run(HERE/name)
        decision=select()
        assert decision==read_json('decision.json')
        integration(decision['selected'])
        print(json.dumps(decision,indent=2))
