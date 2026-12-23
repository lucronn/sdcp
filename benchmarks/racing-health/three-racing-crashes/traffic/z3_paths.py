"""Read the first actual steering and camera differences on the general winner's Z3 road."""
import argparse
import sys
from pathlib import Path
from courses import HERE,HEALTH
from pair import read,save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import steering


def compare(pair,rescue):
    entrant=read(HERE/'builds.json')
    selected,trial=(pair/('z3-'+r) for r in ('release','trial'))
    assert read(selected/'practice.json')['notebook_sha256']==entrant['release']['notebook']
    assert read(trial/'practice.json')['notebook_sha256']==entrant['trial']['notebook']
    assert read(rescue/'practice.json')['notebook_sha256']==read(HERE.parent/'builds.json')['life1']['notebook']
    assert all(read(d/'practice.json')['practice_racing_layout']['seed']==473280 for d in (selected,trial,rescue))
    return dict(selected=steering(selected,trial),single_reply=steering(rescue,trial))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('pair',type=Path)
    p.add_argument('rescue',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=compare(a.pair.resolve(),a.rescue.resolve())
    if a.check:
        assert result==read(HERE/'z3-camera.json')
    else:
        save(HERE/'z3-camera.json',result)
    print([(n,r['first_different_request'],r['first_different_picture']) for n,r in result.items()])
