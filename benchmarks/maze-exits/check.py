"""Replay the paired score, delivery and route checks from the public practice records."""
import csv
import gzip
from hashlib import sha256
import json
from pathlib import Path

from maze_pixels import read_picture, walking_distances, stationary_exit_charge

HERE = Path(__file__).resolve().parent
FIELDS = ('floor', 'battery', 'nutrients', 'score')


def ledger(path):
    with gzip.open(path, 'rt', newline='') as file:
        turns = list(csv.DictReader(file))
    for row in turns:
        for field in ('frame', 'ack_frame', 'run_frame', *FIELDS):
            row[field] = int(row[field]) if row[field] else None
    return turns


def accepted(source, following):
    return (following['ok'] == '1' and following['ack_tool'] == source['tool']
            and following['ack_frame'] == following['frame'] and following['run_frame'] is not None
            and source['frame'] <= following['run_frame'] <= following['frame'])


def first_change(before, after):
    for index, (left, right) in enumerate(zip(before, after)):
        if (left['frame'], left['image']) != (right['frame'], right['image']):
            return dict(status='different_source', frame=left['frame'], other_frame=right['frame'])
        if (left['tool'], left['key']) != (right['tool'], right['key']):
            return dict(status='changed_control', frame=left['frame'], image=left['image'],
                        before=left['key'] or left['tool'], trial=right['key'] or right['tool'],
                        before_accepted=index + 1 < len(before) and accepted(left, before[index+1]),
                        trial_accepted=index + 1 < len(after) and accepted(right, after[index+1]))
    return dict(status='same_prefix', frames=min(len(before), len(after)))


def check_run(info, rows, photos):
    frames = [r['frame'] for r in rows]
    expected = set(range(4, 12000, 4))
    assert frames == sorted(set(frames)) and set(frames) <= expected
    assert sorted(expected - set(frames)) == info['missing_decisions']
    assert info['decisions'] == len(rows) and info['seconds'] == 600
    by_frame = {r['frame']: r for r in rows}
    pictured = [r for r in rows if all(r[k] is not None for k in FIELDS)]
    assert all(r['floor'] * r['nutrients'] == r['score'] and 0 <= r['battery'] <= 50 for r in pictured)
    assert max(r['score'] for r in pictured) == info['peak_score']
    assert max(r['floor'] for r in pictured) == info['max_floor']
    for picture in info['pictures']:
        row = by_frame[picture['frame']]
        assert row['image'] == picture['sha256']
        board, hud = photos[picture['sha256']]
        assert hud == picture['hud']
        if picture['role'] == 'opening':
            # The initial HUD reads 1 nutrient, floor 1, and 0 points until the first move.
            assert hud == dict(floor=1, nutrients=1, battery=50, score=0)
        else:
            assert {k: row[k] for k in FIELDS} == hud
        assert walking_distances(board) == picture['walking_steps']
    if info['date'] == '2026-04-17':
        entries = [b['frame'] for a, b in zip(pictured, pictured[1:]) if a['floor'] == 13 and b['floor'] == 14]
        originals = [p for p in info['pictures'] if p['role'] == 'floor-14 entry']
        assert [p['frame'] for p in originals] == entries
        assert all(p['walking_steps']['battery'] == 12 for p in originals)
    peak = next(p for p in info['pictures'] if p['role'] == 'peak')
    assert peak['hud']['score'] == info['peak_score']
    first = next(p for p in info['pictures'] if p['role'] == 'opening')
    assert (first['hud']['floor'], first['hud']['nutrients'], first['hud']['battery']) == (1, 1, 50)
    assert sha256(photos[first['sha256']][0].encode()).hexdigest() == info['opening_layout']
    print(f"{info['date']} {info['policy']}: {info['peak_score']} points, "
          f"floor {info['max_floor']}, {len(rows):,} decisions")


def main():
    report = json.loads((HERE/'comparison.json').read_text())
    photos, runs = {}, {}
    for digest, relative in report['originals'].items():
        path = (HERE/relative).resolve()
        assert path.is_relative_to(HERE.parent) and path.name == digest + '.jpg'
        assert sha256(path.read_bytes()).hexdigest() == digest
        photos[digest] = read_picture(path)
    for sample in report['stationary_routes']:
        board, hud = photos[sample['sha256']]
        assert stationary_exit_charge(board, hud['battery']) == sample['best_exit_at_entry_charge']
        assert stationary_exit_charge(board, sample['required_entry_charge']) >= sample['target_exit_charge']
        assert all(stationary_exit_charge(board, charge) < sample['target_exit_charge']
                   for charge in range(1, sample['required_entry_charge']))
    for name, info in report['runs'].items():
        rows = ledger(HERE/(name+'.csv.gz'))
        check_run(info, rows, photos)
        runs[name] = rows
    clean = True
    for date, change in report['first_change'].items():
        names = [date+'-'+suffix for suffix in ('before', 'trial')]
        before, trial = (report['runs'][name] for name in names)
        assert before['opening_layout'] == trial['opening_layout'] and before['seed'] == trial['seed']
        assert change == first_change(*(runs[name] for name in names))
        if change['status'] == 'changed_control':
            assert change['image'] in photos
        clean &= (change['status'] == 'changed_control' and change['before_accepted'] and change['trial_accepted'])
        clean &= all(not info['missing_decisions'] and not any(info['errors'].values()) for info in (before, trial))
    april, september = report['runs']['apr-trial'], report['runs']['sep-trial']
    promoted = clean and april['peak_score'] > 252 and april['max_floor'] >= 15 and september['peak_score'] >= 264
    assert promoted == report['promoted']
    print('Selected the trial notebook.' if promoted else 'Retained the previous notebook.')


if __name__ == '__main__':
    main()
