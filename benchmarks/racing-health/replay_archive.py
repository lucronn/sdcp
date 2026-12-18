"""Run frozen ordinary racer callbacks on original pictures and accepted programs."""
import argparse
import gzip
import hashlib
import json
import lzma
from pathlib import Path
import sys
from types import SimpleNamespace

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE/'courses'))
from generated import policy, BRIEF


def replay(folder, base, candidate):
    original = policy(base)()
    trial = policy(candidate)()
    with gzip.open(folder/'frames.jsonl.gz','rt') as stream:
        frames = [json.loads(line) for line in stream]
    raw=lzma.decompress((folder/'frames.mjpg.xz').read_bytes())
    images={}
    for n,offset,count,digest,_ in frames:
        picture = raw[offset:offset+count]
        assert hashlib.sha256(picture).hexdigest()==digest
        images[digest]=picture
    checked, changed, first = 0, 0, None
    with gzip.open(folder/'decisions.jsonl.gz','rt') as decisions:
        for line in decisions:
            row=json.loads(line)
            f=row['frame']
            obs=SimpleNamespace(frame=f, elapsed_s=f/20, image=images[row['photo']],
                                frames=[(n/20,images[h]) for n,h in row['strip']],
                                info=dict(BRIEF, fps=20, grid_frames=4), program=row['program'],
                                last_action=row['previous_receipt'],held=row['held'])
            old=original.step(obs,[]);new=trial.step(obs,[])
            assert [old.tool,old.params]==row['action'], f
            checked+=1
            if [new.tool,new.params]!=row['action']:
                changed+=1
                if first is None:
                    first={'frame':f,'picture':row['photo'],'base':row['action'],'variant':[new.tool,new.params]}
    return dict(checked=checked,changed=changed,first=first)


if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','base','candidate'): ap.add_argument(name,type=Path)
    args=ap.parse_args()
    print(json.dumps(replay(args.folder,args.base,args.candidate),indent=2))
