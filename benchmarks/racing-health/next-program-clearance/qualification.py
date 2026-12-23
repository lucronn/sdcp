"""Apply the staged selection to the frozen near-term contact notebook."""
import argparse
from courses import HERE
from compare import GROUPS
from pair import read,save


def qualify():
    package=read(HERE/'package.json')
    builds=read(HERE/'builds.json')
    assert package['notebook']==builds['trial']['notebook'] and package['agent']==builds['trial']['agent']
    assert package['installed_tests']==737 and len(package['native_helpers'])==6
    observed={}
    all_roads={}
    for g,roads in GROUPS.items():
        path=HERE/(g+'.json')
        if path.exists():
            result=read(path)
            assert set(result['roads'])==set(roads)
            assert result['passed']==all(result['checks'].values())
            observed[g]=result['passed']
            assert set(all_roads).isdisjoint(result['roads'])
            all_roads.update(result['roads'])
    assert 'primary' in observed
    required={'primary','remaining','unseen','stock','saves'}
    if (HERE/'stock-results.json').exists():
        other=read(HERE/'stock-results.json')
        assert other['package']==package and set(other['games'])=={'blarglike','cavebots','asteroid_capitalist'}
        assert set(other['saves'])=={'flat','nested'}
        observed['stock']=other['stock_passes']
        observed['saves']=all(r['cells']==24 for r in other['saves'].values())
    passed=required==set(observed) and all(observed.values())
    if passed:
        assert len(all_roads)==46
    totals={role:{k:sum(p[role][k] for p in all_roads.values()) for k in ('best','crashes','missing','controls')}
            for role in ('release','trial')}
    return dict(passed=passed,gates=observed,unrun=sorted(required-set(observed)),tested_roads=len(all_roads),
                totals=totals,previous=builds['release']['notebook'],candidate=builds['trial']['notebook'],
                selected=builds['trial' if passed else 'release']['notebook'],source=package['source'])


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    a=cli.parse_args()
    result=qualify()
    if a.check:assert result==read(HERE/'qualification.json')
    else:save(HERE/'qualification.json',result)
    print(result)
