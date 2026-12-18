"""Reproduce the four corrected digs, the separate Linux readings and the notebook decision."""
import csv
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import re

from PIL import Image
from check import check as check_run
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


def select():
    rows={p:observations(p) for p in POLICIES}
    reports={p:read_json(f'{p}/summary.json') for p in POLICIES}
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
        print(json.dumps(decision,indent=2))
