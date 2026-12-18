"""Replay archived public pictures through both frozen contest callbacks."""
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import struct
import sys
from time import thread_time_ns
from types import ModuleType
from zipfile import ZIP_DEFLATED, ZipFile


def digest(raw):
    return sha256(raw).hexdigest()


def packed(path, value):
    path.write_bytes(gzip.compress(json.dumps(value,separators=(',',':')).encode(),mtime=0))


def notebook(label, path, expected, helpers):
    blob=path.read_bytes()
    assert digest(blob)==expected['notebook']
    cell=''.join(json.loads(blob)['cells'][0]['source'])
    assert cell.startswith('%%writefile agent.py\n')
    source=cell.split('\n',1)[1].encode()
    assert digest(source)==expected['source']
    obj=ModuleType(label)
    obj.__file__=str(helpers/'agent.py')
    sys.modules[label]=obj
    exec(compile(source,obj.__file__,'exec'),obj.__dict__)
    return obj


def observations(directory, official):
    from gga.protocol import Observation
    game=json.loads((official/'games.json').read_text())['games']['cavebots']
    public={k:game[k] for k in ('description','controls','title')}
    prior_turn=None
    pointer=None
    sequence=[]
    with (directory/'pictures.stream').open('rb') as source:
        for line in (directory/'turns.jsonl').read_text().splitlines():
            row=json.loads(line)
            frame,size=struct.unpack('>II',source.read(8))
            jpeg=source.read(size)
            assert size==row['image_bytes']==len(jpeg) and digest(jpeg)==row['image_sha256'] and frame==row['frame']
            ack=row['previous']
            if prior_turn and ack.get('ok') is True and ack.get('tool')==prior_turn['tool'] and 'x' in prior_turn['params']:
                pointer=[prior_turn['params'][k] for k in ('x','y')]
            info=dict(public,game_id='cavebots',width=1600,height=900,fps=20,grid_frames=row['grid_frames'])
            obs=Observation(image=jpeg,frame=frame,elapsed_s=row['seconds'],held={'pointer':pointer},last_action=ack,info=info)
            sequence.append((obs,row))
            prior_turn=row
        assert source.read(1)==b''
    receipt=json.loads((directory/'practice.json').read_text())
    assert receipt['steps']==len(sequence) and not any(receipt[k] for k in ('refused','agent_errors','dropped'))
    return sequence


def pixel_evidence(base, trial, sequence, out):
    manager=trial.CaveManager()
    log=[]
    seen=set()
    with ZipFile(out/'bands.zip','w',compression=ZIP_DEFLATED,compresslevel=9) as archive:
        for obs,row in sequence:
            a=base.cave_image(obs.image,bands=True,resource_first=True)
            b=trial.cave_image(obs.image,bands=True,resource_first=True)
            rgb=a.source_rows(*manager.hud_source_rows)
            assert rgb.mode=='RGB' and rgb.size==(800,27)
            raw=rgb.tobytes()
            key=digest(raw)
            if key not in seen:
                seen.add(key)
                archive.writestr(key,raw)
            ink=base.cave_ink(a.crop((0,498,960,526)))
            labels=tuple(ink.crop((x,0,x+62,28)).histogram()[255] for x in (14,337,656))
            values=tuple(base.cave_number(ink,x) for x in (123,416,749)) if min(labels)>=90 else None
            reused=raw==manager.hud_pixels
            actual=manager.read_balances(b)
            assert actual==values and manager.hud_pixels==raw
            log.append(dict(frame=obs.frame,jpeg=row['image_sha256'],source=key,ink=digest(ink.tobytes()),
                            labels=labels,base=values,trial=actual,reused=reused))
    packed(out/'pixels.json.gz',log)


def measure(base, trial, sequence, out):
    # Separate an untimed count of policy cache hits from timed calls.
    manager=trial.Agent()
    initial=manager.cave.read_balances
    hit_counts=Counter()
    reads=set()
    hits=set()
    def read(view):
        previous=manager.cave.hud_pixels
        result=initial(view)
        current=manager.cave.hud_pixels
        hit_counts['read']+=1
        reads.add(obs.frame)
        if current is not None and current is previous:
            hit_counts['hit']+=1
            hits.add(obs.frame)
        return result
    manager.cave.read_balances=read
    for obs,_ in sequence:manager.step(obs,[])
    elapsed=[]
    actions=[]
    for round_id in range(6):
        arms=[base.Agent(),trial.Agent()]
        ns=[[],[]]
        for i,(obs,row) in enumerate(sequence):
            moved=[None,None]
            for side in ((0,1) if (round_id+i)%2==0 else (1,0)):
                start=thread_time_ns()
                action=arms[side].step(obs,[])
                elapsed_ns=thread_time_ns()-start
                ns[side].append(elapsed_ns)
                moved[side]=[action.tool,action.params]
            assert moved[0]==moved[1],(round_id,obs.frame,moved)
            if round_id==0:actions.append(dict(frame=obs.frame,jpeg=row['image_sha256'],read=obs.frame in reads,
                                               hit=obs.frame in hits,
                                               archived=[row['tool'],row['params']],base=moved[0],trial=moved[1]))
            else:assert moved[0]==actions[i]['base']
        if round_id:elapsed.append(ns)
    packed(out/'calls.json.gz',dict(actions=actions,thread_cpu_ns=elapsed,balances=dict(hit_counts)))


if __name__=='__main__':
    root,official,out=map(Path,sys.argv[1:4])
    host=sys.argv[4]
    out.mkdir(parents=True,exist_ok=True)
    helpers=root/'control/notebook'
    sys.path[:0]=[str(helpers),str(official)]
    import jpeg_rows
    assert jpeg_rows._decoder() is not None
    frozen=json.loads((root/'frozen.json').read_text())
    base=notebook('base_cave_policy',Path(sys.argv[5]),frozen['base'],helpers)
    trial=notebook('trial_cave_policy',root/'trial.ipynb',frozen['trial'],helpers)
    sequence=observations(root/(host+'-before'),official)
    pixel_evidence(base,trial,sequence,out)
    measure(base,trial,sequence,out)
    print(host, 'checked',len(sequence),'pictures and five paired callback passes')
