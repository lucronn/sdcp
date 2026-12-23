"""Recompute selection from the registered race, stock, save and package evidence."""
import argparse
from hashlib import sha256
from pathlib import Path
from courses import HERE, read
from pair import save


def decide(archive):
    builds=read(HERE/'builds.json')
    primary=read(HERE/'primary.json')
    regression=read(HERE/'qualified-regression.json')
    stock=read(HERE/'stock-results.json')
    package=read(HERE/'package.json')
    assert package==stock['package']
    assert package['notebook']==builds['trial']['notebook'] and package['agent']==builds['trial']['agent']
    assert sha256(archive.read_bytes()).hexdigest()==package['source']
    assert package['installed_tests']==721 and len(package['native_helpers'])==6
    assert len(primary['roads'])==6 and len(regression['roads'])==11
    assert set(stock['saves'])=={'flat','nested'} and len(stock['games'])==3
    assert all(row['cells'] == 24 for row in stock['saves'].values())
    for evidence in (primary,regression):
        assert all(evidence['checks'].values())==evidence['passes']
    assert all(r['passed'] for r in stock['games'].values())==stock['stock_passes']
    gates=dict(primary=primary['passes'],regression=regression['passes'],stock=stock['stock_passes'],
               saves=True,installed_package=True)
    passed=all(gates.values())
    return dict(passed=passed,selected=builds['trial' if passed else 'release']['notebook'],
        previous=builds['release']['notebook'],candidate=builds['trial']['notebook'],gates=gates,
        primary=primary['checks'],regression=regression['checks'],
        stock={name:dict(controls=r['controls'],camera_frames=r['camera_frames'],passed=r['passed'])
               for name,r in stock['games'].items()}, saves={name:r['cells'] for name,r in stock['saves'].items()},
        source=package['source'],installed_tests=package['installed_tests'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=decide(a.archive)
    dest=HERE/'qualification.json'
    if a.check:
        assert result==read(dest)
    else:
        save(dest,result)
    print(result['gates'],result['selected'])
