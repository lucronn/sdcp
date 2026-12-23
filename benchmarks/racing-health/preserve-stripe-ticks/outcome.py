"""Summarize the native road gates and compare the two wider-turn trials on shared courses."""

import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
read = lambda p: json.loads(p.read_bytes())


def measure():
    previous = HERE.parent / read(HERE / 'prior-study.json')['study']
    courses = read(HERE / 'courses.json')
    assert len(courses['primary']) == 21 and len(courses['unseen']) == 8
    previous_courses = read(previous / 'courses.json')
    assert courses['primary'] == {**previous_courses['primary'], **previous_courses['unseen']}
    builds = read(HERE / 'builds.json')
    assert builds['release'] == read(previous / 'builds.json')['release']
    package = read(HERE / 'package.json')
    assert (
        package['notebook'] == builds['trial']['notebook'] and package['agent'] == builds['trial']['agent']
    )
    assert package['installed_tests'] == 760 and len(package['native_helpers']) == 6
    games = read(HERE / 'other-games.json')
    assert games['candidate'] == package['notebook']
    matching = sum(v['matching'] for v in games['games'].values())
    assert matching == 746
    records = {g: read(HERE / (g + '.json')) for g in courses}
    proposals = read(HERE / 'stripe-decisions.json')
    old_roads = {n: p for g in previous_courses for n, p in read(previous / (g + '.json'))['roads'].items()}
    known = {}
    for road, old in old_roads.items():
        new = records['primary']['roads'][road]
        assert new['release']['layout'] == old['release']['layout']
        known[road] = {
            key: dict(score=entry['best'], crashes=entry['crashes'])
            for key, entry in [
                ('earlier_release', old['release']),
                ('release', new['release']),
                ('earlier_wide', old['trial']),
                ('stripe', new['trial']),
            ]
        }
    for group, data in records.items():
        assert set(data['roads']) == set(courses[group])
        assert data['passed'] == all(data['checks'].values())
        for name, pair in data['roads'].items():
            assert proposals[name]['decisions'] == pair['trial']['controls']
    flags = [p['used_wider'] for r in proposals.values() for p in r['comparisons']]
    photographed = [
        v for r in proposals.values() for p in r['comparisons'] for v in p['camera_after_reply']
    ]
    readable = [v for v in photographed if v['stripe'] in ('green', 'purple')]
    return dict(
        known=known,
        earlier_totals={
            name: {key: sum(r[name][key] for r in known.values()) for key in ('score', 'crashes')}
            for name in ('earlier_release', 'release', 'earlier_wide', 'stripe')
        },
        measured_totals={g: d['totals'] for g, d in records.items()},
        failed={g: [k for k, v in d['checks'].items() if not v] for g, d in records.items()},
        qualifies_for_extended_tests=all(d['passed'] for d in records.values()),
        wider_used=sum(flags),
        wider_declined_to_keep_stripe=len(flags) - sum(flags),
        projected_ticks=len(photographed),
        readable_ticks=len(readable),
        matching_stripe_ticks=sum(v['projected_on'] == (v['stripe'] == 'green') for v in readable),
        matching_other_game_replies=matching,
        candidate=builds['trial']['notebook'],
        released=builds['release']['notebook'],
    )


if __name__ == '__main__':
    result = measure()
    if '--check' in sys.argv:
        assert result == read(HERE / 'outcome.json')
    else:
        (HERE / 'outcome.json').write_text(json.dumps(result, indent=2) + '\n')
    print({k: v for k, v in result.items() if k != 'known'})
