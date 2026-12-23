"""Locate the first actual cross-host control difference for each frozen notebook."""
import argparse
from itertools import zip_longest
import json
from pathlib import Path
from study import HERE
from pair import read


def compare(linux,mac,*,builds=None):
    if builds is None:
        builds=read(HERE/'builds.json')
    data={}
    for role in ('release','trial'):
        races=[root/('f-'+role) for root in (linux,mac)]
        packages=[read(r/'practice.json') for r in races]
        inputs=[[json.loads(s) for s in (r/'turns.jsonl').read_bytes().splitlines()] for r in races]
        assert all(r['notebook_sha256']==builds[role]['notebook'] for r in packages)
        assert len({r['racing_opening']['layout_sha256'] for r in packages})==1
        assert all(r['practice_racing_layout']['seed']==223607 for r in packages)
        first=None
        matched=0
        for l,m in zip_longest(*inputs):
            if l is None or m is None or l['frame']!=m['frame'] or (l['tool'],l['params'])!=(m['tool'],m['params']):
                first={host:(dict(frame=r['frame'],seconds=r['frame']/r['fps'],tool=r['tool'],params=r['params'],image=r['image_sha256']) if r is not None else None)
                       for host,r in [('linux',l),('mac',m)]}
                break
            matched+=1
        data[role]=dict(matching_prefix=matched,first_difference=first,
                        score_by_host={host:p['racing']['best_visible'] for host,p in zip(('linux','mac'),packages)},
                        crashes_by_host={host:len(p['racing']['completed_scores']) for host,p in zip(('linux','mac'),packages)},
                        turns_by_host={host:p['steps'] for host,p in zip(('linux','mac'),packages)})
    return data


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('linux',type=Path)
    cli.add_argument('mac',type=Path)
    a=cli.parse_args()
    print(json.dumps(compare(a.linux,a.mac),indent=2))
