"""Verify this held-out comparison using only the public ledgers and pictured maze."""
from argparse import ArgumentParser
from collections import deque
from hashlib import sha256
import json
from pathlib import Path
import sys

from compare import compare, load_run

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'maze-exits'))
sys.path.insert(0, str(HERE.parent / 'maze-reserves'))
from maze_pixels import read_picture
from verify import minimum_charge


def remember_failure(targets, chain):
    """Work back through at most 24 completed rooms and the room where charge ran out."""
    target = 1
    for key, gain in reversed(chain):
        if key not in targets and len(targets) == 96:
            del targets[next(iter(targets))]
        targets[key] = max(target, targets.get(key, 0))
        board = key[1]
        required = minimum_charge(board, target) if board.count('b') <= 5 else None
        if gain is not None:
            measured = max(1, target - gain)
            required = measured if required is None else min(measured, required)
        if required is None:
            break
        target = required


def find_revisit(rows, at_frame=None):
    """Rebuild the first qualifying opening, or check one specified opening."""
    targets = {}
    crossed = deque(maxlen=24)
    start_layout = visit = last_frame = last_cadence = last_floor = last_food = None
    depleted = False
    for index, row in enumerate(rows):
        frame, cadence = row['frame'], row['grid_frames']
        board, counters = row['observed_board'], row['observed_counters']
        floor, food, battery, score = (counters.get(k) for k in ('floor','nutrients','battery','score'))
        visible = len(board) == 600 and board.count('@') == board.count('>') == 1
        ack = row['previous']
        clean = (last_cadence == cadence and frame == last_frame + cadence
                 and ack.get('ok') is True and ack.get('frame') == frame
                 and not any(ack.get(k) for k in ('error','notice','dropped','replaced')))
        last_frame, last_cadence = frame, cadence
        layout = board.replace('f', '.')
        if visible and (floor, food, battery) == (1, 1, 50) and (depleted or start_layout is None):
            if depleted and layout != start_layout:
                targets.clear()
                clean = False
            start_layout, depleted = layout, False
        if battery == 0:
            depleted = True
        if not clean:
            crossed.clear()
            visit = last_floor = last_food = None
        if not visible or None in (floor, food, battery):
            continue
        if min(floor, food) < 1 or not 0 < battery <= 50 or score != floor * food:
            if clean and visit and battery == 0 and floor == last_floor and food >= 1 and score == floor * food:
                remember_failure(targets, [*crossed, (visit[0], None)])
            crossed.clear()
            visit = last_floor = last_food = None
            continue
        if last_food is not None and food < last_food:
            crossed.clear()
            visit = last_floor = None
        if floor != last_floor:
            crossing = clean and last_floor is not None and floor == last_floor + 1
            if crossing and visit:
                crossed.append((visit[0], battery - visit[1]))
            else:
                crossed.clear()
            visit = None
            if crossing and set(board) <= set('#.@fb>'):
                key = floor, layout
                if key in targets and (at_frame is None or frame == at_frame):
                    return dict(frame=frame, sha256=row['image_sha256'], floor=floor,
                                exit_target=targets[key], preceding_controls_matched=index)
                visit = key, battery
        last_floor, last_food = floor, food
    return None


def verify_date(folder, experiment):
    report = json.loads((folder/'comparison.json').read_text())
    runs = {label: load_run(folder/label) for label in ('before','selected')}
    measured = compare(*runs['before'], *runs['selected'])
    assert measured == report['measurements']
    seen = {label: {r['frame']: r for r in rows} for label, (_,rows) in runs.items()}
    photos = {}
    for digest, source in report['pictures'].items():
        assert len(digest) == 64 and all(c in '0123456789abcdef' for c in digest)
        photo = folder/'pictures'/(digest+'.jpg')
        assert sha256(photo.read_bytes()).hexdigest() == digest
        board, counters = read_picture(photo)
        assert counters == source['hud']
        for use in source['uses']:
            row = seen[use['run']][use['frame']]
            assert (digest,board,counters) == (row['image_sha256'],row['observed_board'],row['observed_counters'])
        photos[digest] = board, counters

    opportunities = {}
    for label, (receipt, rows) in runs.items():
        summary = measured['runs'][label]
        assert summary['date'] == folder.name and summary['requested_s'] == summary['played_s'] == experiment['game_seconds']
        assert (summary['notebook'],summary['source']) == (experiment['notebooks'][label],experiment['sources'][label])
        assert (summary['grid']['cadence'],summary['grid']['fps']) == (experiment['grid_frames'],experiment['fps'])
        assert summary['opening'] and summary['opening']['sha256'] in photos
        for attempt, recorded in zip(summary['attempts'],receipt['maze_attempts'],strict=True):
            for role in ('opening','deepest','peak'):
                shot = attempt.get(role)
                if shot:
                    assert photos[shot['sha256']][1] == {k:shot[k] for k in ('floor','nutrients','battery','score')}
            if death := recorded.get('depletion'):
                assert photos[death['sha256']][1]['battery'] == 0
        opportunity = find_revisit(rows)
        assert opportunity == report['opportunities'][label]
        if opportunity:
            assert opportunity['sha256'] in photos
        opportunities[label] = opportunity
        print(f"{folder.name} {label}: {summary['peak']['score']:,} points, floor {summary['deepest']['floor']}, "
              f"{summary['grid']['observed']}/{summary['grid']['scheduled']} observations")

    difference = measured['first_difference']
    if difference['status'] == 'changed_control':
        assert difference['sha256'] in photos
    learning = report['learning']
    assert learning['source_sha256'] == experiment['sources']['selected'] and learning['turns'] == len(seen['selected'])
    first = opportunities['selected']
    assert learning['first_matched_opening'] == (dict(frame=first['frame'],floor=first['floor'],target=first['exit_target']) if first else None)
    failure = learning['first_failure']
    if failure:
        assert seen['selected'][failure['frame']]['image_sha256'] == failure['image']
        assert photos[failure['image']][1]['battery'] == 0
        chain = failure['chain']
        assert [s['frame'] for s in chain] == sorted(set(s['frame'] for s in chain))
        assert chain[-1]['frame'] < failure['frame'] and chain[-1]['floor'] == photos[failure['image']][1]['floor']
        assert [s['floor'] for s in chain] == list(range(chain[0]['floor'],chain[-1]['floor']+1))
        crossings = []
        for i, room in enumerate(chain):
            board, counters = photos[room['image']]
            assert seen['selected'][room['frame']]['image_sha256'] == room['image']
            assert (board,counters['battery'],counters['floor']) == (room['board'],room['entry_charge'],room['floor'])
            gain = chain[i+1]['entry_charge']-room['entry_charge'] if i+1<len(chain) else None
            assert gain == room['charge_gain']
            crossings.append(((room['floor'],board.replace('f','.')),gain))
        targets = {}
        remember_failure(targets,crossings)
        assert [targets[key] for key,_ in crossings] == [s['exit_target'] for s in chain]
    focus = learning['first_changed_decision']
    if focus:
        board, counters = photos[focus['opening_image']]
        assert first and first['frame'] <= focus['opening_frame'] <= difference['frame'] == focus['frame']
        assert counters['floor'] == focus['floor'] and sha256(board.replace('f','.').encode()).hexdigest() == focus['opening_layout']
        assert seen['selected'][focus['opening_frame']]['image_sha256'] == focus['opening_image']
        matched = find_revisit(runs['selected'][1],focus['opening_frame'])
        assert matched and matched['exit_target'] == focus['exit_target']
    return any(opportunities.values())


def main():
    experiment = json.loads((HERE/'experiment.json').read_text())
    parser = ArgumentParser(description=__doc__)
    parser.add_argument('date',nargs='?',choices=experiment['dates'],help='verify a single practice date')
    args = parser.parse_args()
    if args.date:
        verify_date(HERE/args.date,experiment)
        return
    first, fallback = experiment['dates']
    dates = [first]
    if not verify_date(HERE/first, experiment):
        verify_date(HERE/fallback, experiment)
        dates.append(fallback)
    assert sorted(p.parent.name for p in HERE.glob('*/comparison.json')) == dates


if __name__ == '__main__':
    main()
