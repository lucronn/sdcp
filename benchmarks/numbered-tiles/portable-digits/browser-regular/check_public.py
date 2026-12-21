"""Rebuild the notebook and rescore the archived Debian games and videos."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tarfile
from tempfile import TemporaryDirectory
from film import verify
from qualify import qualify, digest, read
from board_profile import measure
from rebuild import build

def check(study, hosted=False):
    base=study.parent
    saved=read(study/'results.json')
    identity=read(study/'frozen.json')
    assert digest(study/'debian-originals.tar.gz')==saved['evidence_sha256']
    assert digest(base/'practice-source.tar.gz')==identity['parent_source']
    assert digest(study/'practice-source.tar.gz')==identity['source']
    with TemporaryDirectory() as temp:
        work=Path(temp)
        def unpack(src,dest):
            with tarfile.open(src) as a:a.extractall(dest,filter='data')
        unpack(study/'debian-originals.tar.gz',work/'new')
        unpack(base/'live-evidence.tar.gz',work/'first')
        (work/'frozen.json').write_bytes((study/'frozen.json').read_bytes())
        (work/'original-boards.tar.gz').symlink_to(base/'original-boards.tar.gz')
        result=qualify(work/'new',work,work/'first/live')
        assert result==saved['qualification']
        for i,role,src in ((0,'parent',base),(1,'candidate',study)):
            build(src/'practice-source.tar.gz',work/role,work/(role+'.ipynb'),identity[role])
        assert (work/'candidate.ipynb').stat().st_size-(work/'parent.ipynb').stat().st_size==identity['notebook_extra_bytes']
        earlier=read(base/'frozen.json')
        assert identity['parent']==earlier['candidate'] and identity['incumbent']==earlier['parent']
        assert identity['incumbent_extra_bytes']==earlier['notebook_extra_bytes']+identity['notebook_extra_bytes']<=32768
        observed=read(work/'new/development-openings.json')
        for side in ('3','4'):
            trace=read(study/'liberation-opening-profiles.json')
            for profile in trace['profiles'].values():
                assert profile[side]['jpeg']==observed[side]['jpeg']
        for side,record in zip([3,4],saved['films'],strict=True):
            movie=study/record['file']
            got=verify(work/'new/live',side,movie)
            assert all(got[k]==record[k] for k in ('sha256','frames','duration_s','fps'))
        selection=saved['selection']
        assert selection['candidate']==identity['candidate'] and selection['before']==identity['incumbent']
        if selection['selected']:
            assert result['qualified'] and selection['after']==identity['candidate']
        else:
            assert selection['before']==selection['after']
        if hosted:
            profile=measure(work,work/'parent.ipynb',work/'candidate.ipynb')
            from qualify import verify_archive_positions
            assert verify_archive_positions(profile,base/'original-boards.tar.gz')
    return dict(games=len(result['games']),films=len(saved['films']),selected=selection['selected'],qualified=result['qualified'])

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('study',type=Path)
    parser.add_argument('--hosted-linux',action='store_true')
    args=parser.parse_args()
    print(json.dumps(check(args.study.resolve(),args.hosted_linux),indent=2))
