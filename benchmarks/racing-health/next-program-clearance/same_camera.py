"""Compare both actual entrants on the same selected-racer camera and delivered key history."""
import argparse
import json
from hashlib import sha256
from pathlib import Path
import sys
from courses import HERE
from pair import inspect,read,save


def compare(folder, source, kit):
    sys.path[:0]=[str(source),str(kit)]
    builds=read(HERE/'builds.json')
    assert sha256((source/'agent.py').read_bytes()).hexdigest()==builds['trial']['agent']
    assert read(folder/'practice.json')['notebook_sha256']==builds['release']['notebook']
    replay=inspect(folder,'release',replay_only=True,builds=builds)
    turns=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
    changed=[]
    for turn,row in zip(turns,replay['choices'],strict=True):
        assert turn['frame']==row['frame'] and turn['image_sha256']==row['image']
        original=[turn['tool'],turn['params']]
        if original!=row['choice']:
            changed.append(dict(frame=row['frame'],image=row['image'],original=original,trial=row['choice']))
    assert len(changed)+replay['matches']==len(turns)
    return dict(controls=len(turns),differences=changed)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    for name in ('folder','source','kit','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=compare(a.folder.resolve(),a.source.resolve(),a.kit.resolve())
    if a.check:
        assert result==read(a.output)
    else:
        save(a.output,result)
