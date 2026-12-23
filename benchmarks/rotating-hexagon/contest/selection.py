"""Apply the published release conditions to the original short, long and public game scorecards."""
from argparse import ArgumentParser
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
PUZZLE=HERE.parent


def read(path):
    return json.loads(path.read_bytes())


def selection():
    current=read(HERE/'results.json')
    previous=read(PUZZLE/'results.json')
    archive=read(HERE/'archives.json')
    package=read(PUZZLE/'turns/package.json')
    builds=read(PUZZLE/'turns/builds.json')
    history=read(HERE/'racing-history.json')
    original=read(PUZZLE/'archives.json')['assets']
    seeds=read(PUZZLE/'turns/courses.json')
    fresh=[previous['pairs']['mac/'+name] for name,s in seeds.items() if s['group']=='fresh']
    pairs={k:v['attempts'][v['selected_attempt']] for k,v in current['pairs'].items()}
    registration=read(HERE/'courses.json')
    public=[pairs[k] for k,v in registration.items() if v['game']!='rotation']
    long=[pairs[k] for k,v in registration.items() if v['game']=='rotation']
    totals=current['puzzle_totals']
    gates=dict(
        short_boards=(all(r['complete'] for r in previous['runs'].values()) and len(fresh)==2
                      and all(f['steering']>=f['start'] for f in fresh) and sum(f['steering']-f['start'] for f in fresh)>0),
        stock=len(public)==4 and all(p['passed'] for p in public),
        longer_boards=(len(long)==2 and all(p['passed'] for p in long) and None not in totals.values() and totals['steering']>totals['start']),
        racing_history=len(history['roads'])==46 and history['controls']==26654 and history['changed']==0,
        saves=len(current['saves'])==2 and all(v['notebook']==package['notebook'] and v['cells']==25 for v in current['saves'].values()),
        package=(package['agent']==builds['trial']['agent'] and package['notebook']==builds['trial']['notebook']==original['steering-notebook']['sha256']
                 and package['source']==original['steering-source']['sha256'] and package['installed_tests']==746 and len(package['native_helpers'])==6),
        native_jobs=(set(archive['assets'])==set(registration) and len(archive['jobs'])==len(registration)
                     and all(j['conclusion']=='success' for j in archive['jobs'].values())))
    passed=all(gates.values())
    return dict(passed=passed,gates=gates,selected=builds['trial' if passed else 'release']['notebook'],
                candidate=package['notebook'],source=package['source'],previous=builds['release']['notebook'],
                public_pairs=len(public),puzzle_totals=totals,racing_decisions=history['controls'])


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    result=selection()
    if args.check:
        assert result==read(HERE/'qualification.json')
    else:
        (HERE/'qualification.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result)
