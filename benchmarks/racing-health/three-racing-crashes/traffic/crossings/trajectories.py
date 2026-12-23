"""Compare every native picture and steering request in the Z3 rescue and T tie."""
import argparse
from pathlib import Path
import sys
from courses import HERE,HEALTH
from pair import read,save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import steering


def compare(primary,rescue):
    identities=read(HERE/'builds.json')
    def race(name, role):
        folder=primary/name/(name+'-'+role)
        assert read(folder/'practice.json')['notebook_sha256']==identities[role]['notebook']
        return folder
    assert read(rescue/'practice.json')['notebook_sha256']==read(HERE.parents[1]/'builds.json')['life1']['notebook']
    return {'z3_against_single_reply':steering(rescue,race('z3','trial')),
            'z3_against_release':steering(race('z3','release'),race('z3','trial')),
            't_against_release':steering(race('t','release'),race('t','trial'))}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('primary',type=Path)
    p.add_argument('rescue',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=compare(a.primary.resolve(),a.rescue.resolve())
    if a.check:
        assert result==read(HERE/'trajectories.json')
    else:
        save(HERE/'trajectories.json',result)
    print(result)
