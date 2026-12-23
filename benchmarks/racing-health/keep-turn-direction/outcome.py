"""Recompute the registered road criteria and distinguish each trial's coverage."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'visible-lookahead'))
from pair import read, save


def summarize():
    pins, builds = read(HERE / 'package.json'), read(HERE / 'builds.json')
    assert pins['agent'] == builds['trial']['agent'] and pins['notebook'] == builds['trial']['notebook']
    assert pins['installed_tests'] == 757 and len(pins['native_helpers']) == 6
    seeds = read(HERE / 'courses.json')
    groups = {g:read(HERE / (g + '.json')) for g in seeds}
    assert len(seeds['primary']) == 13 and len(seeds['unseen']) == 8
    for group, audited in groups.items():
        assert audited['passed'] == all(audited['checks'].values())
        assert set(audited['roads']) == set(seeds[group])
    earlier = HERE.parent / 'later-side-contact'
    prior = {k:p for group in ('primary', 'unseen') for k,p in read(earlier / (group+'.json'))['roads'].items()}
    old_clean = [n for n,p in read(earlier / 'unseen.json')['roads'].items() if not p['release']['crashes']]
    rescued = [n for n,p in prior.items() if p['release']['crashes'] and not p['trial']['crashes']]
    assert len(old_clean) == 7 and len(rescued) == 3
    roads = groups['primary']['roads']
    pictured = read(HERE / 'pictured-turns.json')
    clocks = {name:pair['trial']['controls'] for group in groups.values() for name,pair in group['roads'].items()}
    assert set(clocks) == set(pictured) and all(row['decisions'] == clocks[n] for n,row in pictured.items())
    compatibility = read(HERE / 'other-games.json')
    assert compatibility['candidate'] == builds['trial']['notebook']
    assert [compatibility['games'][n]['matching'] for n in ('blarglike','cavebots','asteroid_capitalist','hextris')] == [149,149,149,299]
    history = read(HERE / 'previous-roads.json')
    assert history['original_controls'] == 11980 and history['compared'] == builds
    same_keys = sum([v for v in c['original'] if v] == [v for v in c['wider'] if v]
                    for row in pictured.values() for c in row['accepted'])
    return dict(same_active_keys_retimed=same_keys, group_passed={g:r['passed'] for g,r in groups.items()},
                group_totals={g:r['totals'] for g,r in groups.items()},
                failed={g:[k for k,ok in r['checks'].items() if not ok] for g,r in groups.items()},
                qualifies_for_extended_tests=all(r['passed'] for r in groups.values()),
                formerly_rescued={str(seeds['primary'][n]):{role:roads[n][role]['crashes'] for role in ('release','trial')} for n in rescued},
                seven_clean_scores={role:sum(roads[n][role]['best'] for n in old_clean) for role in ('release','trial')},
                accepted=sum(len(r['accepted']) for r in pictured.values()),
                different_direction_rejected=sum(len(r['direction_rejections']) for r in pictured.values()),
                matching_other_decisions=sum(r['matching'] for r in compatibility['games'].values()),
                original=builds['release']['notebook'], candidate=builds['trial']['notebook'])


if __name__ == '__main__':
    report = summarize()
    if '--check' in sys.argv:
        assert report == read(HERE / 'outcome.json')
    else:
        save(HERE / 'outcome.json', report)
    print(report)
