"""Compare the trial's real history with the earlier wide driver's corresponding 12 races."""
import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'return-reserve'))
from assess import parsed, steering
from pair import read, save


def measure(prior, current, timing):
    old = HERE.parent / 'later-side-contact'
    traced = read(HERE.parent / 'turn-timing/earlier-directions.json')
    old_ids, new_ids = read(old / 'builds.json'), read(HERE / 'builds.json')
    new_scores = read(HERE / 'primary.json')['roads']
    repeats = read(HERE / 'repeats.json').get('primary', []) if (HERE / 'repeats.json').exists() else []
    earlier_repeats = read(old / 'repeats.json') if (old / 'repeats.json').exists() else {}
    result = {}
    for group, courses in read(old / 'roads.json').items():
        scores = read(old / (group + '.json'))['roads']
        for n, seed in courses.items():
            batch = group + '-repeat' if n in earlier_repeats.get(group, []) else group
            old_race = prior / batch / n / (n+'-trial')
            new_race = current / ('primary-repeat' if n in repeats else 'primary') / n / (n+'-trial')
            for folder, ids in ((old_race,old_ids),(new_race,new_ids)):
                assert read(folder/'practice.json')['notebook_sha256'] == ids['trial']['notebook']
            comparison = steering(old_race, new_race)
            refused = next((q for q in traced[n]['accepted'] if not q['kept_horizontal_order']), None)
            frame = comparison['first_different_request']
            same_reason = (frame is None and refused is None and not comparison['differing_pictures'])
            choices = None
            if frame is not None:
                choices = []
                for folder in (old_race, new_race):
                    turn = next(q for q in parsed(folder,'turns.jsonl') if q['frame'] == frame)
                    choices.append([turn['tool'],turn['params']])
                same_reason = bool(refused and frame == refused['frame'] and
                                   comparison['picture_at_request'] == [refused['picture']]*2 and
                                   comparison['matched_prior_pictures'] >= frame)
            entries = (scores[n]['trial'], new_scores[n]['trial'])
            assert entries[0]['layout'] == entries[1]['layout']
            result[n] = dict(seed=seed, first_previously_rejected=refused, actual=comparison, choices=choices,
                             first_difference_explained=same_reason, best=[r['best'] for r in entries],
                             crashes=[r['crashes'] for r in entries])
    name = 'timing3'
    previous = timing / 'unseen' / name
    latest = current / ('primary-repeat' if name in repeats else 'primary') / name
    older_ids = read(HERE.parent / 'turn-timing/builds.json')
    on_problem_road = {}
    for role in ('release','trial'):
        left, right = (p / (name + '-' + role) for p in (previous, latest))
        assert read(left/'practice.json')['notebook_sha256'] == older_ids[role]['notebook']
        assert read(right/'practice.json')['notebook_sha256'] == new_ids[role]['notebook']
        on_problem_road[role] = steering(left,right)
    return dict(earlier_wide=result, timing_road_629503=on_problem_road)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('previous',type=Path)
    cli.add_argument('current',type=Path)
    cli.add_argument('timing',type=Path)
    cli.add_argument('--check',action='store_true')
    args=cli.parse_args()
    values=measure(args.previous.resolve(), args.current.resolve(), args.timing.resolve())
    if args.check:
        assert values == read(HERE / 'wide-driver.json')
    else:
        save(HERE / 'wide-driver.json',values)
    rows=values['earlier_wide']
    print(sum(v['first_difference_explained'] for v in rows.values()), 'of', len(rows))
