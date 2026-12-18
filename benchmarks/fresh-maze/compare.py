"""Compare saved Blarglike practice runs by their visible counters and action receipts."""
import argparse
import gzip
from hashlib import sha256
import json
import re
from math import isclose
from pathlib import Path


def hud(row):
    h = row.get('hud')
    if not isinstance(h, dict):
        return None
    if not all(type(h.get(k)) is int for k in ('floor', 'nutrients', 'battery', 'score')):
        return None
    if h['floor'] < 1 or h['nutrients'] < 0 or not 0 <= h['battery'] <= 50:
        return None
    return h if h['score'] == h['floor'] * h['nutrients'] else None


def image_id(value):
    return isinstance(value,str) and re.fullmatch(r'[0-9a-f]{64}',value) is not None


def snapshot(row):
    return dict(frame=row['frame'], seconds=row['seconds'], sha256=row.get('image_sha256'), **hud(row))


def next_room(receipt, rows, focus):
    """Read the next room's charge on this attempt after the first changed move."""
    stop = next((a['first_observed_frame'] for a in receipt['maze_attempts']
                 if a['first_observed_frame'] > focus['frame']),None)
    for row in rows:
        if row['frame'] <= focus['frame']:
            continue
        if stop is not None and row['frame'] >= stop:
            break
        counters, board = hud(row), row.get('observed_board','')
        if not counters or len(board) != 600 or board.count('@') != 1 or board.count('>') != 1:
            continue
        if counters['floor'] == focus['floor'] + 1:
            return dict(status='pictured_arrival', **snapshot(row),
                        layout_sha256=sha256(board.replace('f','.').encode()).hexdigest(),
                        met_exit_target=counters['battery'] >= focus['exit_target'])
        if counters['floor'] == focus['floor'] and counters['battery'] == 0:
            return dict(status='pictured_depletion', **snapshot(row))
        if counters['floor'] != focus['floor']:
            return dict(status='different_floor', **snapshot(row))
    return dict(status='attempt_ended' if stop is not None else 'time_limit')


def delivery(row, following):
    if following is None:
        return dict(accepted=False, receipt=None)
    ack = following.get('previous') or {}
    issued = row['frame']
    run, received, applied = (ack.get(k) for k in ('run_frame', 'received_frame', 'frame'))
    ok = (following['frame'] == issued + row['grid_frames']
          and ack.get('ok') is True and ack.get('tool') == row['tool']
          and not any(ack.get(k) for k in ('error', 'notice', 'dropped', 'replaced'))
          and all(type(v) is int for v in (run, received, applied))
          and issued <= run <= received <= applied == following['frame'])
    return dict(accepted=ok, receipt=ack)


def grid(receipt, rows):
    if not rows or receipt.get('game') != 'blarglike' or receipt.get('steps') != len(rows):
        raise ValueError('Expected a Blarglike receipt and its complete decision ledger')
    cadence = rows[0]['grid_frames']
    if type(cadence) is not int or cadence <= 0:
        raise ValueError('Expected a positive decision cadence')
    timed = next((r for r in rows if r['seconds'] > 0), None)
    fps = round(timed['frame'] / timed['seconds']) if timed is not None else 0
    if fps <= 0 or not all(r.get('grid_frames') == cadence and type(r['frame']) is int
                           and isclose(r['seconds'], r['frame'] / fps, abs_tol=.00051) for r in rows):
        raise ValueError('Inconsistent public frame clock')
    duration = receipt['minutes'] * 60
    expected = range(cadence, round(duration * fps), cadence)
    frames = [r['frame'] for r in rows]
    if frames != sorted(set(frames)) or any(f not in expected for f in frames):
        raise ValueError('Decision frames must be ordered, unique and on the scheduled grid')
    return dict(fps=fps, cadence=cadence, scheduled=len(expected), observed=len(rows),
                missing_frames=sorted(set(expected).difference(frames)))


def opening_proof(picture, row):
    if not picture or row is None:
        return None
    if ((picture.get('floor'), picture.get('nutrients'), picture.get('battery')) != (1, 1, 50)
            or picture.get('score') not in (0, 1) or picture.get('frame') != row['frame']
            or not image_id(picture.get('sha256')) or row.get('image_sha256') != picture['sha256']):
        return None
    return {k:picture[k] for k in ('frame','seconds','sha256','floor','nutrients','battery','score')}


def attempt_results(receipt, rows):
    attempts = receipt.get('maze_attempts') or []
    positions = {r['frame']: i for i, r in enumerate(rows)}
    starts = [a['first_observed_frame'] for a in attempts]
    if starts != sorted(set(starts)) or any(f not in positions for f in starts):
        raise ValueError('Attempt boundaries disagree with the observed decisions')
    result = []
    chain = True
    for i, a in enumerate(attempts):
        if a['ordinal'] != i + 1:
            raise ValueError('Attempt ordinals are out of order')
        start = positions[starts[i]]
        stop = positions[starts[i+1]] if i + 1 < len(starts) else len(rows)
        opening = opening_proof(a.get('opening'), rows[start])
        points = [r for r in rows[start:stop] if hud(r) is not None]
        peak = snapshot(max(points, key=lambda r: r['hud']['score'])) if points else None
        deepest = snapshot(max(points, key=lambda r: r['hud']['floor'])) if points else None
        reported = a.get('peak')
        if reported and (not peak or reported['frame'] != peak['frame'] or reported['score'] != peak['score']
                         or (peak['sha256'] and reported['sha256'] != peak['sha256'])):
            raise ValueError(f"Peak picture disagrees with attempt {a['ordinal']}")
        if peak and not peak['sha256'] and reported and image_id(reported.get('sha256')):
            peak['sha256'] = reported['sha256']
            if deepest['frame'] == peak['frame']:
                deepest['sha256'] = peak['sha256']
        restart = a.get('restart') or {}
        confirmed = False
        if i and opening:
            index = positions.get(restart.get('issued_frame'))
            end = attempts[i-1].get('depletion') or {}
            deplete_at = positions.get(end.get('frame'))
            if index is not None and deplete_at is not None and positions[starts[i-1]] <= deplete_at <= index < start:
                state = hud(rows[deplete_at])
                source, after = rows[index:index+2]
                confirmed = bool(state and state['battery'] == 0 and rows[deplete_at].get('image_sha256')
                                 and end.get('sha256') == rows[deplete_at]['image_sha256']
                                 and source['tool'] == 'press_key' and str((source.get('params') or {}).get('key')).lower() == 'r'
                                 and after['frame'] == restart.get('acknowledged_frame') and delivery(source,after)['accepted'])
        chain = bool(chain and opening and (a['origin'] == 'first_opening' if not i else
                     a['origin'] == 'verified_restart' and confirmed))
        result.append(dict(attempt=i+1, start_frame=starts[i], origin=a['origin'], status=a['status'],
                           opening=opening, restart_confirmed=confirmed, chain_verified=chain,
                           peak=peak, deepest=deepest))
    return result


def first_difference(left, right, cadence, scheduled):
    previous = 0
    for i, (a,b) in enumerate(zip(left,right)):
        if a['frame'] != previous + cadence or b['frame'] != previous + cadence:
            return dict(status='observation_gap', verified_prefix=i, next_frames=[a['frame'],b['frame']])
        if not image_id(a.get('image_sha256')) or not image_id(b.get('image_sha256')):
            return dict(status='missing_source_hash', frame=a['frame'], verified_prefix=i)
        if a['image_sha256'] != b['image_sha256']:
            return dict(status='different_pictures', frame=a['frame'], verified_prefix=i,
                        sources=[a['image_sha256'],b['image_sha256']])
        if (a['tool'],a.get('params')) != (b['tool'],b.get('params')):
            outcomes = {}
            for label, row, seq in (('before',a,left),('selected',b,right)):
                after = seq[i+1] if i+1<len(seq) else None
                outcomes[label] = dict(tool=row['tool'], params=row.get('params'), **delivery(row,after))
            return dict(status='changed_control', verified_prefix=i, frame=a['frame'], seconds=a['seconds'],
                        sha256=a['image_sha256'], **outcomes)
        previous = a['frame']
    count = min(len(left),len(right))
    if len(left) != len(right):
        return dict(status='observation_gap', verified_prefix=count,
                    next_frames=[rows[count]['frame'] if count<len(rows) else None for rows in (left,right)])
    return dict(status='identical_decisions' if count==scheduled else 'same_observed_prefix', verified_prefix=count)


def summarize(receipt, rows):
    clock = grid(receipt, rows)
    attempts = attempt_results(receipt, rows)
    pictured = [r for r in rows if hud(r) is not None]
    peak = snapshot(max(pictured,key=lambda r:r['hud']['score'])) if pictured else None
    deep = snapshot(max(pictured,key=lambda r:r['hud']['floor'])) if pictured else None
    return dict(date=receipt.get('practice_date'), seed=receipt['seed'], notebook=receipt['notebook_sha256'],
                source=receipt.get('source_sha256'), requested_s=receipt['minutes']*60, played_s=receipt['game_s'],
                errors={k:receipt.get(k) for k in ('agent_errors','refused','dropped')}, grid=clock,
                opening=attempts[0]['opening'] if attempts else None,
                peak=peak, deepest=deep, attempts=attempts)


def compare(before_receipt,before_rows,selected_receipt,selected_rows):
    previous, selected = summarize(before_receipt,before_rows),summarize(selected_receipt,selected_rows)
    missing = []
    for k in ('date','seed','requested_s'):
        if previous[k] is None or previous[k] != selected[k]:
            missing.append(k)
    if not previous['opening'] or not selected['opening'] or previous['opening']['sha256'] != selected['opening']['sha256']:
        missing.append('opening')
    if any(previous['grid'][k]!=selected['grid'][k] for k in ('fps','cadence')):
        missing.append('clock')
    difference = (dict(status='unmatched_runs', fields=missing) if missing else
                  first_difference(before_rows,selected_rows,previous['grid']['cadence'],previous['grid']['scheduled']))
    target = previous['peak']['score'] if previous['peak'] else None
    events = {}
    for name, rows in (('before',before_rows),('selected',selected_rows)):
        points = [r for r in rows if hud(r) and target is not None]
        reached = next((r for r in points if r['hud']['score'] >= target),None)
        beat = next((r for r in points if r['hud']['score'] > target),None)
        events[name] = dict(first_observed_match_s=reached['seconds'] if reached else None,
                            first_observed_beat_s=beat['seconds'] if beat else None)
    return dict(runs=dict(before=previous,selected=selected), first_difference=difference,
                previous_peak=target, time_to_previous_peak=events)


def load_run(folder):
    receipt = json.loads((folder/'practice.json').read_text())
    path = folder/'turns.jsonl'
    if path.is_file():
        with path.open() as stream:
            rows = [json.loads(line) for line in stream]
    else:
        with gzip.open(folder/'turns.jsonl.gz','rt') as stream:
            rows = [json.loads(line) for line in stream]
    return receipt,rows


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('before',type=Path)
    parser.add_argument('selected',type=Path)
    args=parser.parse_args()
    print(json.dumps(compare(*load_run(args.before),*load_run(args.selected)),indent=2))
