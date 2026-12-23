"""Check the paired Linux clocks, prior layout identities, scorecards and first steering differences."""
import argparse
from pathlib import Path
import sys

from courses import COURSES, HERE, HEALTH, PRIMARY, REMAINING, UNOPENED
from pair import read, save
from race_scorecards import audited_roads
sys.path.insert(0, str(HEALTH/'return-reserve'))
from assess import steering

GROUPS = dict(primary=PRIMARY, remaining=REMAINING, unseen=tuple(UNOPENED))


def compare(root, group, repeat=None):
    names = GROUPS[group]
    entries = {n:COURSES[n] for n in names}
    rows = audited_roads(root, read(HERE/(group+'-labels.json')), HERE, entries)
    folders = {n:root/n for n in names}
    if repeat:
        registered = read(HERE/'repeats.json')[group]
        assert set(registered) == {n for n,p in rows.items() if not all(r['complete'] for r in p.values())}
        repeated = audited_roads(repeat, read(HERE/(group+'-repeat-labels.json')), HERE,
                                 {n:entries[n] for n in registered})
        for n,p in repeated.items():
            assert p['release']['layout'] == rows[n]['release']['layout']
            rows[n] = p
            folders[n] = repeat/n
    previous = HEALTH/'next-program-clearance'
    prior = {n:p['trial'] for g in ('primary','remaining','unseen')
             for n,p in read(previous/(g+'.json'))['roads'].items()}
    if (HERE / 'courses.json').is_file():
        earlier = HERE / 'prior-study.json'
        history = HEALTH / (read(earlier)['study'] if earlier.is_file() else 'later-side-contact')
        prior.update({n: p['release'] for g in ('primary', 'unseen')
                      for n, p in read(history / (g + '.json'))['roads'].items()})
    checks = {'clocks':all(r['complete'] for p in rows.values() for r in p.values())}
    paths = {}
    for name, pair in rows.items():
        original, candidate = pair['release'], pair['trial']
        if group == 'unseen':
            assert original['layout'] not in {r['layout'] for r in prior.values()}
        else:
            assert original['layout'] == prior[name]['layout']
        paths[name] = steering(folders[name]/(name+'-release'), folders[name]/(name+'-trial'))
        if group == 'unseen':
            continue
        if name == 'open6':
            def first(row):
                return (row['crash_frames']+[row['seconds']*20])[0], (row['cards']+[row['final']])[0]
            end, points = first(original)
            trial_end, trial_points = first(candidate)
            checks[name+'_first_end'] = trial_end > end
            checks[name+'_first_points'] = trial_points > points
            checks[name+'_score'] = candidate['best'] > original['best']
            checks[name+'_crashes'] = candidate['crashes'] < original['crashes']
        else:
            checks[name+'_score'] = candidate['best'] >= original['best']
            checks[name+'_crashes'] = candidate['crashes'] <= original['crashes']
    totals = {role:{k:sum(pair[role][k] for pair in rows.values()) for k in ('best','crashes','controls','missing')}
              for role in ('release','trial')}
    if group == 'primary' and (HERE / 'courses.json').is_file():
        checks['all_familiar_clean'] = totals['trial']['crashes'] == 0
    if group == 'unseen':
        assert len({p['trial']['layout'] for p in rows.values()}) == len(rows)
        checks.update(score=totals['trial']['best']>=totals['release']['best'],
                      crashes=totals['trial']['crashes']<=totals['release']['crashes'],
                      retained_finishes=all(p['release']['crashes'] or not p['trial']['crashes'] for p in rows.values()))
    return dict(roads=rows, comparisons=paths, totals=totals, checks=checks, passed=all(checks.values()))


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('group',choices=GROUPS)
    cli.add_argument('--repeat',type=Path)
    cli.add_argument('--check',action='store_true')
    cli.add_argument('--first',action='store_true')
    a=cli.parse_args()
    result=compare(a.root.resolve(),a.group,a.repeat)
    path=HERE/(('first-' if a.first else '')+a.group+'.json')
    if a.check:
        assert result == read(path)
    else:
        save(path,result)
    print([(n,p['release']['best'],p['trial']['best'],p['release']['crashes'],p['trial']['crashes']) for n,p in result['roads'].items()])
