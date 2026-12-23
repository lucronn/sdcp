"""Select a notebook only after inspecting the complete registered comparisons."""
import argparse
from courses import HERE,PRIMARY,REMAINING
from scoring import totals
from pair import read,save


def qualification():
    familiar=read(HERE/'familiar.json')
    unseen=read(HERE/'unseen.json')
    stock=read(HERE/'stock-results.json')
    package=read(HERE/'package.json')
    src=read(HERE/'builds.json')
    assert set(familiar['roads'])==set(PRIMARY) and set(unseen['roads'])==set(REMAINING)
    assert len(PRIMARY)==22 and len(REMAINING)==8
    assert stock['package']==package and package['installed_tests']==728 and len(package['native_helpers'])==6
    assert package['notebook']==src['trial']['notebook'] and package['agent']==src['trial']['agent']
    assert set(stock['games'])=={'asteroid_capitalist','cavebots','blarglike'}
    assert set(stock['saves'])=={'flat','nested'}
    gates=dict(familiar=familiar['passed'],unseen=unseen['passed'],stock=stock['stock_passes'],
               saves=all(s['cells']==24 for s in stock['saves'].values()),installed_package=True)
    passed=all(gates.values())
    roads={**familiar['roads'],**unseen['roads']}
    return dict(passed=passed,previous=src['release']['notebook'],candidate=src['trial']['notebook'],
                selected=src['trial' if passed else 'release']['notebook'],gates=gates,
                all_roads=totals(roads),unseen=unseen['totals'],
                crash_free={role:sum(r[role]['crashes']==0 for r in roads.values()) for role in ('release','trial')},
                scores={relation:[n for n,row in roads.items() if sign(row['trial']['best']-row['release']['best'])==value]
                        for relation,value in [('higher',1),('equal',0),('lower',-1)]},
                source=package['source'],installed_tests=package['installed_tests'])


def sign(number):
    return (number>0)-(number<0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    a=p.parse_args()
    result=qualification()
    if a.check: assert result==read(HERE/'qualification.json')
    else: save(HERE/'qualification.json',result)
    print(result)
