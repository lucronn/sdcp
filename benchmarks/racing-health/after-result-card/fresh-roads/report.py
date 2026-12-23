"""Recalculate the fresh-road and control results from the retained organizer runs."""
import argparse
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
STUDY = HERE.parent
HEALTH = STUDY.parent
sys.path.insert(0, str(STUDY))
from compare import compare

os.environ['SDCP_CLEARANCE_STUDY'] = STUDY.name
sys.path.insert(0, str(HEALTH / 'racing-side-clearance'))
from courses import COURSES
from race_scorecards import audited_roads, cards


def read(path):
    return json.loads(path.read_bytes())


def earlier_layouts():
    studies = ('next-program-clearance', 'racing-side-clearance', 'later-side-contact', 'turn-timing',
               'keep-turn-direction', 'preserve-stripe-ticks', 'clear-the-whole-turn', 'keep-height-on-costly-turns')
    layouts = set()
    for study in studies:
        for group in ('primary','unseen','remaining'):
            path = HEALTH / study / f'{group}.json'
            if path.is_file():
                layouts.update(pair['release']['layout'] for pair in read(path)['roads'].values())
    return layouts


def measured_pair(root, repeats, study, name, course, builds, labels):
    number = course[0]
    original = root / name
    was_incomplete = any(not read(original / f'{role}-audit.json')['complete'] for role in ('release','trial'))
    path = repeats if was_incomplete else root
    if path is None:
        raise ValueError(f'{name} needs complete paired clocks')
    paths = [path / name / f'{name}-{role}' for role in ('release','trial')]
    used_labels = {card['score_crop'] for race in paths for card, _ in cards(race)}
    verified = audited_roads(path, {k: labels[k] for k in used_labels}, study, {name: course})[name]
    pair = compare(path, {name: number}, builds)[name]
    assert pair['release']['first_result_decision'] == pair['trial']['first_result_decision']
    for role in ('release','trial'):
        pair[role]['best_life'] = verified[role]['best']
        pair[role]['pictured_card_scores'] = verified[role]['cards']
    if was_incomplete:
        pair['original_clock'] = {
            role: read(original / f'{role}-audit.json')['decision_grid'] for role in ('release','trial')}
    return pair


def measure(root, repeats=None):
    builds = read(STUDY / 'builds.json')
    groups = {'fresh': read(STUDY / 'courses.json')['unseen'], 'controls': read(HERE / 'controls.json')}
    labels = read(HERE / 'score-labels.json')
    result = {}
    layouts = set()
    historical = earlier_layouts()
    for group, cases in groups.items():
        roads = {}
        for name in cases:
            pair = measured_pair(root, repeats, STUDY, name, COURSES[name], builds, labels)
            layout = pair['release']['layout']
            assert layout not in layouts
            if group == 'fresh':
                assert layout not in historical
            layouts.add(layout)
            roads[name] = pair
        totals = {role: {key: sum(p[role][key] for p in roads.values())
                         for key in ('best_life','crashes','turns','camera_frames')}
                  for role in ('release','trial')}
        old, new = totals['release'], totals['trial']
        changed = [name for name,p in roads.items() if p['first_different_control'] is not None]
        clean = [name for name,p in roads.items() if p['release']['crashes'] == 0]
        clean_preserved = all(roads[n]['trial']['crashes'] == 0 and
                              roads[n]['first_different_control'] is None and
                              roads[n]['first_different_image'] is None for n in clean)
        checks = {'clean_courses_exact': clean_preserved}
        if group == 'fresh':
            checks.update(points=new['best_life'] >= old['best_life'], crashes=new['crashes'] <= old['crashes'],
                          exercised_after_crash=bool(changed))
        else:
            checks.update(points=new['best_life'] > old['best_life'], crashes=new['crashes'] < old['crashes'])
        result[group] = dict(roads=roads, totals=totals, clean_release_roads=clean, changed_steering=changed,
                             checks=checks, passed=all(checks.values()))
    result['earlier_distinct_layouts'] = len(historical)
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('recordings', type=Path)
    parser.add_argument('--repeats', type=Path)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    result = measure(args.recordings, args.repeats)
    target = HERE / 'results.json'
    if args.check:
        assert read(target) == result
    else:
        target.write_text(json.dumps(result, indent=2) + '\n')
    for name in ('fresh','controls'):
        print(name, result[name]['totals'], result[name]['checks'])
