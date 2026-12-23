"""Decide which frozen entrant met the published road, stock and save tests."""
import argparse
from courses import HERE, COURSES
from pair import read, save


def qualify():
    primary=read(HERE/'primary.json')
    wider=read(HERE/'regression.json')
    stock=read(HERE/'stock-results.json')
    package=read(HERE/'package.json')
    ids=read(HERE/'builds.json')
    roads={**primary['roads'], **wider['roads']}
    assert len(roads)==len(COURSES)==22 and set(roads)==set(COURSES)
    assert set(stock['games'])=={'blarglike','cavebots','asteroid_capitalist'}
    assert set(stock['saves'])=={'flat','nested'} and all(s['cells']==24 for s in stock['saves'].values())
    assert package==stock['package'] and package['installed_tests']==726 and len(package['native_helpers'])==6
    gates=dict(primary=primary['passed'],remaining=wider['passed'],stock=stock['stock_passes'],
               saves=True,installed_package=True)
    passed=all(gates.values())
    def total(names):
        return {role: {key:sum(roads[n][role][key] for n in names) for key in ('best','crashes','controls','missing')}
                for role in ('release','trial')}
    return dict(passed=passed,selected=ids['trial' if passed else 'release']['notebook'],
                previous=ids['release']['notebook'],candidate=ids['trial']['notebook'],gates=gates,
                primary=primary['checks'],regression=wider['checks'],all_roads=total(roads),
                fresh_roads=total(('new2','new3','new4')),source=package['source'],installed_tests=package['installed_tests'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    result=qualify()
    if args.check:
        assert result==read(HERE/'qualification.json')
    else:
        save(HERE/'qualification.json',result)
    print(result)
