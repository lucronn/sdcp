"""Compare native steering and pictures with the original Z3 rescue and the T and V release."""
import argparse
from pathlib import Path
import sys
from courses import HERE, HEALTH
from pair import read, save
sys.path.insert(0,str(HEALTH/'return-reserve'))
from assess import steering


def compare(root, old_z):
    ids=read(HERE/'builds.json')
    previous=read(HEALTH/'three-racing-crashes/traffic/crossings/builds.json')
    assert read(old_z/'practice.json')['notebook_sha256']==previous['trial']['notebook']
    registered=read(HERE/'repeat-registration.json') if (HERE/'repeat-registration.json').exists() else {}
    def folder(name,role):
        group='familiar-repeat' if name in registered.get('familiar',()) else 'familiar'
        case=root/group/name/(name+'-'+role)
        assert read(case/'practice.json')['notebook_sha256']==ids[role]['notebook']
        return case
    return dict(z3_release=steering(folder('z3','release'),folder('z3','trial')),
                z3_previous_trial=steering(old_z,folder('z3','trial')),
                t_release=steering(folder('t','release'),folder('t','trial')),
                v_release=steering(folder('v','release'),folder('v','trial')))


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('old_z',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=compare(a.root.resolve(),a.old_z.resolve())
    if a.check: assert result==read(HERE/'steering.json')
    else: save(HERE/'steering.json',result)
    print({k:(r['differing_requests'],r['differing_pictures']) for k,r in result.items()})
