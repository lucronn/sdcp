"""Locate the two-point T deficit in the complete repeat's native racing pictures."""
import argparse
from functools import lru_cache
from hashlib import sha256
from itertools import groupby
from pathlib import Path
import sys
from courses import HERE,HEALTH
from pair import read,save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import parsed,timeline,steering
from t_assess import keys_at


def measure(root,source,kit):
    sys.path[:0]=[str(source),str(kit)]
    from agent import track_image
    from race_score import read_race_score,read_racing_line
    roads=[root/('t-'+role) for role in ('release','trial')]
    for role,road in zip(('release','trial'),roads,strict=True):
        assert read(road/'practice.json')['notebook_sha256']==read(HERE/'builds.json')[role]['notebook']
        assert read(root/(role+'-audit.json'))['complete']
    path=steering(*roads)
    first=path['first_different_request']
    pictures=[timeline(parsed(road,'packets.jsonl')) for road in roads]
    assert set(pictures[0])==set(pictures[1])==set(range(1,2397))

    @lru_cache(maxsize=48)
    def reading(road,key):
        raw=(road/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(raw).hexdigest()==key
        board=track_image(raw)
        scene,score=read_race_score(board)
        assert scene=='racing' and score is not None
        return read_racing_line(board),score
    samples=[]
    start=path['first_different_picture']-1
    for frame in range(start,2397):
        old,new=[reading(road,cam[frame]) for road,cam in zip(roads,pictures,strict=True)]
        samples.append((frame,*old,*new))
    assert samples[0][2]==samples[0][4]
    assert (samples[-1][2],samples[-1][4])==(662,660)
    counts={}
    for _,line_a,score_a,line_b,score_b in samples:
        key=str(line_a)+'/'+str(line_b)
        counts[key]=counts.get(key,0)+1
    stretches=[]
    for colors,items in groupby(samples,key=lambda r:(r[1],r[3])):
        group=list(items)
        if colors[0]!=colors[1]:
            stretches.append(dict(start=group[0][0],end=group[-1][0],release=colors[0],trial=colors[1]))
    unseen=[s[0] for s in samples if s[1] not in ('green','purple') or s[3] not in ('green','purple')]
    score_difference=next((s for s in samples if s[2]!=s[4]),None)
    return dict(path=path,request=first,keys=[keys_at(road,first) for road in roads],from_frame=start,to_frame=2396,
        counts=counts,unknown=unseen,different_stripes=stretches,first_different_score=score_difference,
        final_scores=[samples[-1][2],samples[-1][4]])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for name in ('root','source','kit'):
        p.add_argument(name,type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=measure(a.root.resolve(),a.source.resolve(),a.kit.resolve())
    output=HERE/'t-score.json'
    if a.check:
        import json
        assert json.loads(json.dumps(result))==read(output)
    else:
        save(output,result)
    print(result['counts'],result['first_different_score'],result['different_stripes'][:2])
