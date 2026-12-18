"""Rebuild the observations and count valid model moves before the 1.50-second deadline."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import re
from statistics import median
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from road_pixels import measure

LANES=('screenshot','measurements')
COURSES={'a':3204097415,'b':1439506052}
KEYS={'L':'ArrowLeft','R':'ArrowRight','U':'ArrowUp','D':'ArrowDown','N':'','S':'Space'}


def load(path):
    return json.loads(path.read_text())


def compact(data):
    return json.dumps(data,separators=(',',':'))


def parse(text):
    if text=='KEEP':
        return ['skip',{}]
    tokens=list(text) if re.fullmatch('[LRUDNS]+',text) else text.strip().split()
    if not 1<=len(tokens)<=199:
        return None
    steps=[]
    for token in tokens:
        m=re.fullmatch(r'([LRUDNS]{1,2})([0-9]{1,3})?',token)
        if not m:
            return None
        letters,duration=m.groups()
        n=int(duration or 1)
        if not 1<=n<=200 or len(set(letters))!=len(letters):
            return None
        steps.append(dict(keys=[KEYS[k] for k in letters if k!='N'],duration_frames=n))
    steps.append(dict(keys=[],duration_frames=0))
    return ['sequence',{'steps':steps}]


def validate_decision(row,jpeg,lane,turns,services,keys,program,live):
    assert row['lane']==lane and row['model']=='gpt-6.2-sol' and row['effort']=='low' and row['tool_calls']==0
    assert row['turn_digest'] not in turns and len(row['turn_digest'])==64
    turns.add(row['turn_digest'])
    services.add((row['model'],row['provider'],row['service_tier'],row['effort']))
    assert sha256(jpeg).hexdigest()==row['photo']
    values=measure(jpeg) if lane=='measurements' else None
    content=jpeg if values is None else compact(values).encode()
    assert row['reading']==values and len(content)==row['observation_bytes']
    assert sha256(content).hexdigest()==row['content_sha256']
    clock=('The clock runs during your response.' if live else
           "Independent situation. Use only this turn's observation and input context.")
    prompt=(f"{clock} Frame {row['frame']} at 20 frames/second. Current keys and committed program "
            +compact([keys,program])+". Return only your key program.")
    assert len(prompt.encode())==row['common_prompt_bytes']
    assert row['prompt']==prompt+('' if values is None else '\nObserved pixels: '+content.decode())
    ready=(row['ready_ns']-row['seen_ns'])/1e6
    assert 0<row['elapsed_ms']<=row['dispatch_ms']<=ready and 0<=row['projection_ms']<=row['dispatch_ms']
    parsed=parse(row['raw_action'])
    if 'format_error' in row:
        assert parsed is None and row['action']==['skip',{}]
        return ready,False
    assert parsed==row['action']
    return ready,True


def check_warmup(row,turns,services):
    assert row['turn_digest'] not in turns and len(row['turn_digest'])==64 and row['tool_calls']==0
    assert row['model']=='gpt-6.2-sol' and row['effort']=='low' and parse(row['answer']) is not None
    assert row['instructions_sha256']==load(HERE/'protocol.json')['instructions_sha256']
    turns.add(row['turn_digest'])
    services.add((row['model'],row['provider'],row['service_tier'],row['effort']))


def audit(turns=None,services=None,kind="matched"):
    driver=load(HERE/'driver.json')
    assert sha256(driver['driver_instructions'].encode()).hexdigest()==driver['instructions_sha256']==load(HERE/'protocol.json')['instructions_sha256']
    turns=set() if turns is None else turns
    services=set() if services is None else services
    totals={lane:[] for lane in LANES}
    courses={}
    hashes={}
    for course,seed in COURSES.items():
        folder=HERE/kind/course
        data=load(folder/'decisions.json')
        bank=data['bank']
        assert data['seed']==seed
        if kind=='matched':
            assert [s['frame'] for s in bank]==list(range(48,1149,100))
        else:
            assert kind=='fresh' and list(dict.fromkeys(s['window'] for s in bank))==[s['window'] for s in bank]
        hashes[course]=[s['sha256'] for s in bank]
        assert len(data['turns'])==2*len(bank) and set(data['warmups'])==set(LANES)
        for row in data['warmups'].values():
            check_warmup(row,turns,services)
        times={lane:[] for lane in LANES}
        diff=None
        for i,s in enumerate(bank):
            raw=(folder/f"{s['frame']}.jpg").read_bytes()
            assert sha256(raw).hexdigest()==s['sha256']
            group=data['turns'][2*i:2*i+2]
            for lane,row in zip(LANES if i%2==0 else LANES[::-1],group,strict=True):
                assert row['frame']==s['frame']
                ready,valid=validate_decision(row,raw,lane,turns,services,s['held'],s['program'],False)
                times[lane].append((ready,valid)); totals[lane].append((ready,valid))
            if diff is None and group[0]['action']!=group[1]['action']:
                diff=dict(frame=s['frame'],photo=s['sha256'],answers={r['lane']:r['raw_action'] for r in group})
        courses[course]=dict(first_different=diff,lanes={lane:stats(values) for lane,values in times.items()})
    assert len(services)==1
    earlier={sha256(p.read_bytes()).hexdigest() for p in (HERE.parent/'frames').glob('*.jpg')}
    unique=set(hashes['a']+hashes['b'])
    return dict(seen_in_earlier_study=len(unique&earlier),courses=courses,lanes={lane:stats(values) for lane,values in totals.items()},service=list(next(iter(services))),
                unique_pictures=len(set(hashes['a']+hashes['b'])),same_at_scheduled_frame=(sum(a==b for a,b in zip(hashes['a'],hashes['b'])) if kind=='matched' else None))


def stats(values):
    return dict(turns=len(values),valid=sum(v for _,v in values),within_1500ms=sum(v and t<=1500 for t,v in values),
                median_ms=round(median(t for t,_ in values),3) if values else None)


if __name__=='__main__':
    result=audit()
    assert result==load(HERE/'matched-results.json')
    print(json.dumps(result['lanes'],indent=2))
