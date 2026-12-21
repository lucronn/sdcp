"""Verify the rebuilt notebook's separate floor-eight run and its original photographs."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import shutil
import sys
from tempfile import TemporaryDirectory

from measure import CASES,HERE,compare,read,score,unpack,write


def verify(source,originals):
    sys.path.insert(0,str(source.resolve()))
    from dungeon_movement import pictured_hud
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        unpack(CASES['crossing_trial'][0],root/'full')
        unpack(HERE/'repeat.tar.xz',root/'repeat')
        rows=list(map(json.loads,(root/'full/turns.jsonl').read_text().splitlines()))
        summary,short=score(root/'repeat',read(HERE/'identity.json')['candidate'],'2026-09-14',144)
    matched=compare(rows,short)
    assert matched['matching_prefix']==matched['compared']==719
    eligible=[r for r in short if r.get('maze_tiles') and r.get('hud') and
              r['hud']['score']==r['hud']['floor']*r['hud']['nutrients']]
    entry=next(r for r in eligible if r['hud']['floor']==8)
    flower=next(r for r in eligible if r['hud']['floor']==8 and r['hud']['nutrients']>entry['hud']['nutrients'])
    nine=next(r for r in eligible if r['hud']['floor']==9)
    photos={}
    for name,row in [('first-floor-eight',entry),('the-next-flower',flower),('first-floor-nine',nine)]:
        path=HERE/(name+'.jpg')
        if originals:
            shutil.copyfile(originals/f"{row['frame']:05d}.jpg",path)
        jpeg=path.read_bytes()
        assert pictured_hud(jpeg)==row['hud'] and sha256(jpeg).hexdigest()==row['image_sha256']
        photos[name]=dict(frame=row['frame'],seconds=row['seconds'],**row['hud'],sha256=row['image_sha256'])
    return dict(run=summary,comparison=matched,photographs=photos)


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source',type=Path,required=True)
    parser.add_argument('--originals',type=Path)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    result=verify(args.source,args.originals)
    if args.write:
        write(HERE/'repeat.json',result)
    else:
        assert result==read(HERE/'repeat.json')
    print(result['comparison']['matching_prefix'],'identical pictures and controls;',result['photographs']['first-floor-eight'])
