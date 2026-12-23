"""Compare post-exchange pictures and steering replies with the donor's actual run."""

import argparse
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'return-reserve'))
from assess import parsed, read, save, timeline


def difference(left, right, start):
    frames = sorted(t for t in left.keys() | right.keys() if t >= start)
    changed = [t for t in frames if left.get(t) != right.get(t)]
    return dict(
        total=len(frames),
        matching=len(frames) - len(changed),
        first=next(iter(changed), None),
        last=changed[-1] if changed else None,
    )


def track(folder):
    keys = {t['frame']: [t['tool'], t['params']] for t in parsed(folder, 'turns.jsonl')}
    camera = timeline(parsed(folder, 'packets.jsonl'))
    return keys, camera


def measure(root):
    result = read(HERE / 'results.json')
    repeats = read(HERE / 'repeats.json') if (HERE / 'repeats.json').exists() else []
    targets = read(HERE / 'choices.json')
    data = {}
    for road, conclusion in result['conclusions'].items():

        def measured(mode):
            name = road + '-' + mode
            group = 'repeat' if name in repeats else 'first'
            key = group + '/' + name
            return root / key, result['attempts'][key]

        controls, normal = measured('control')
        exchanged, swapped = measured('exchange')
        rows = {}
        for driver, donor in [('release', 'trial'), ('trial', 'release')]:
            original = normal[driver]['race']
            experiment = swapped[driver]['race']
            row = dict(
                eligible=conclusion['eligible'],
                original=original['best'],
                exchanged=experiment['best'],
                original_crashes=original['crash_frames'],
                exchanged_crashes=experiment['crash_frames'],
            )
            if conclusion['eligible']:
                source = controls / (controls.name + '-' + donor)
                crossed = exchanged / (exchanged.name + '-' + driver)
                keys_a, images_a = track(source)
                keys_b, images_b = track(crossed)
                frame = targets[road]['frame']
                assert keys_a[frame] == keys_b[frame] == targets[road][donor]['action']
                assert images_a[frame] == images_b[frame] == targets[road]['picture']
                row['later_decisions'] = difference(keys_a, keys_b, frame + 1)
                row['subsequent_camera'] = difference(images_a, images_b, frame + 1)
                row['matched_donor_history'] = all(
                    v['matching'] == v['total'] for v in (row['later_decisions'], row['subsequent_camera'])
                )
                diff = row['later_decisions']['first']
                if diff is not None:
                    row['next_choice'] = dict(
                        frame=diff,
                        pictures=[images_a[diff], images_b[diff]],
                        actions=[keys_a[diff], keys_b[diff]],
                    )
            rows[driver] = row
        data[road] = rows
    return data


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('recordings', type=Path)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    result = measure(args.recordings.resolve())
    path = HERE / 'aftermath.json'
    if args.check:
        assert result == read(path)
    else:
        save(path, result)
    for road, rows in result.items():
        print(
            road,
            {k: (v['original'], v['exchanged'], v.get('matched_donor_history')) for k, v in rows.items()},
        )
