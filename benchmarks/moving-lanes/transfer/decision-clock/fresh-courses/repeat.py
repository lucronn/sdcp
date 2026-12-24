"""Compare both January attempts, including every missing first-attempt frame."""
import argparse
import json
from pathlib import Path
from audit import records


def agreement(first,repeat):
    common=sorted(first.keys()&repeat.keys())
    changed=[n for n in common if first[n]!=repeat[n]]
    return dict(shared=len(common),matching=len(common)-len(changed),first_difference=next(iter(changed),None),
                only_first=sorted(first.keys()-repeat.keys()),only_repeat=sorted(repeat.keys()-first.keys()))


def audit(root):
    earlier=root/'january'
    repeat=root/'january-repeat'
    result={}
    for role in ('release','trial'):
        def load(parent):
            return json.loads((parent/(role+'.json')).read_bytes())
        a,b=load(earlier),load(repeat)
        for key in ('day','salt','seed','notebook'):
            assert a[key]==b[key]
        old,old_keys,_=records(earlier/'cameras'/role)
        new,new_keys,_=records(repeat/'cameras'/role)
        result[role]=dict(original=a,repeat=b,pictures=agreement(old,new),controls=agreement(old_keys,new_keys))
    pair=json.loads((repeat/'comparison.json').read_bytes())
    hosted=json.loads((repeat/'hosted.json').read_bytes())
    return dict(roles=result,repeat_pair=pair,workflow=hosted['url'],workflow_commit=hosted['headSha'],
                workflow_conclusion=hosted['conclusion'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('games',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(audit(args.games),indent=2)+'\n')
