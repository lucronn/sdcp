"""Verify opening dates, paired game scores, delivered controls and release eligibility."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
from math import ceil
from statistics import median
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
STAIRS = HERE.parent
BENCH = STAIRS.parent
sys.path.insert(0, str(STAIRS))
from run import FEBRUARY, HOLDOUT, OCTOBER

game_checks = run_path(str(STAIRS/'verify.py'))
forks, read_game = game_checks['forks'], game_checks['read_game']
prior = run_path(str(BENCH/'maze-flower-on-battery-route/current-notebook/check.py'))
read_picture = prior['read_picture']
from maze_pixels import printed_date
IDS = json.loads((HERE/'identity.json').read_bytes())
decision_grid = run_path(str(BENCH/'decision-timing/decision-grid/practice_grid.py'))['decision_grid']


def maze_run(slot, role, day, *, folder=HERE/'mac', identities=IDS, allow_first_floor_pair=False):
    identity = identities[role]
    job = json.loads((folder/(slot+'.job.json')).read_bytes())
    assert (job['notebook'], job['date'], job['slot'], job['role'], job['host']) == (identity,day,slot,role,'mac')
    assert job['end_ns'] > job['start_ns']
    summary, rows, files = read_game(folder/(slot+'.tar.xz'),identity,day)
    served = json.loads(files['served.json'])
    assert served['agent'] == identities[role+'_agent']
    practice = json.loads(files['practice.json'])
    grid = decision_grid(list(rows.values()))
    assert grid == practice['decision_grid']
    summary['missed_turn_reasons'] = grid['missed_points']
    summary['timed_gaps'] = [
        dict(issued=gap['issued_frame'], next_frame=gap['next_frame'],
             tool=rows[gap['issued_frame']]['tool'], relay_ms=rows[gap['issued_frame']]['relay_ms'],
             wall_limit_ms=gap.get('wall_limit_ms_range'), wall_latency_s=gap.get('wall_latency_s'))
        for gap in grid['gap_receipts']
    ]
    opening = practice['opening_layout']
    if opening is None and allow_first_floor_pair:
        opening = json.loads(files['early-floor.json'])
        assert all(rows[f]['seconds'] <= 12 for f in opening['frames'])
        summary['layout_witness'] = dict(kind='adjacent first-floor deliveries', frames=opening['frames'])
    assert (opening['columns'],opening['rows'],opening['grid_frames']) == (30,20,4)
    assert len(opening['frames']) == 2 and opening['frames'][1] - opening['frames'][0] == 4
    start = opening.get('full_charge_opening')
    if start:
        frame = start['frame']
        assert allow_first_floor_pair and 0 < frame < opening['frames'][0] and rows[frame]['seconds'] <= 12
        pic = files[f'opening/{frame:05}.jpg']
        assert sha256(pic).hexdigest() == rows[frame]['image_sha256'] == start['image']
        assert printed_date(BytesIO(pic)) == day
        cells, hud = read_picture(BytesIO(pic))
        assert hud == dict(battery=50, nutrients=1, floor=1, score=0)
        assert cells.count('@') == cells.count('>') == 1
        assert ''.join('#' if cell == '#' else '.' for cell in cells) == opening['walls']
        for f in range(4, opening['frames'][-1] + 1, 4):
            counters = rows[f].get('hud') or {}
            assert rows[f].get('key') != 'r' and counters.get('floor', 1) == 1 and counters.get('battery') != 0
            if f <= frame:
                assert counters.get('score', 0) == 0
        summary['layout_witness'] = dict(kind='full-charge picture and two matching first-floor deliveries',
                                         frames=[frame, *opening['frames']], images=[start['image'], *opening['images']])
    for f, digest in zip(opening['frames'],opening['images'],strict=True):
        pic = files[f'opening/{f:05}.jpg']
        assert sha256(pic).hexdigest() == rows[f]['image_sha256'] == digest
        assert printed_date(BytesIO(pic)) == opening['pictured_date'] == day
        board, hud = read_picture(BytesIO(pic))
        assert hud['floor'] == 1
        if start:
            assert hud['nutrients'] > 1 and hud == rows[f]['hud']
        else:
            assert hud['nutrients'] == 1
        assert ''.join('#' if cell=='#' else '.' for cell in board) == opening['walls']
    summary['opening_walls_sha256'] = sha256(opening['walls'].encode()).hexdigest()
    summary['bad_acknowledgements'] = sum(
        ack.get('tool') != left['tool'] or ack.get('frame') != right['frame']
        or ack.get('ok') is not True or any(ack.get(k) for k in ('replaced','error','dropped'))
        for left,right in pairwise(rows.values()) for ack in [right['previous']])
    summary['full_and_clean'] = (job['exit'] == 0 and not summary['wall_capped'] and summary['turn_count'] == 2999
                                 and not any(summary[k] for k in ('errors','refused','dropped','bad_acknowledgements')))
    return summary, rows, files, job


def next_room(rows, files, frame):
    initial = rows[frame]['hud']
    pickup = None
    for turn in rows.values():
        hud = turn.get('hud')
        if turn['frame'] <= frame or not hud or hud['score'] != hud['floor'] * hud['nutrients']:
            continue
        if hud['floor'] < initial['floor'] or hud['battery'] == 0:
            break
        observation = dict(frame=turn['frame'], seconds=turn['seconds'], **hud)
        if hud['floor'] == initial['floor'] and hud['nutrients'] > initial['nutrients'] and pickup is None:
            pickup = observation
        if hud['floor'] > initial['floor']:
            transitions = json.loads(files['practice.json'])['floor_transitions']
            first = next((r['first_new_frame'] for r in transitions
                          if r['old_floor'] == initial['floor'] and r['new_floor'] == hud['floor']
                          and frame <= r['last_old_frame'] < r['first_new_frame'] <= turn['frame']), None)
            return dict(flower_on_previous_floor=pickup, first_delivery=observation,
                        first_rendered_floor_frame=first)
    return dict(flower_on_previous_floor=pickup, first_delivery=None, first_rendered_floor_frame=None)


def pair(label):
    day = {'october':OCTOBER, 'february':FEBRUARY,'holdout':HOLDOUT}[label]
    return paired_games(label, day, label == 'february')


def matched_relay_ms(old, current):
    """Time replies only when the two runs deliver the same previous and current pixels and action."""
    times = {"new_picture":[], "repeated_picture":[]}
    keys = ("image_sha256","tool","params")
    for frame,r in current.items():
        previous = frame-r["grid_frames"]
        if frame not in old or previous not in old or previous not in current:
            continue
        if any(old[frame][key] != r[key] for key in keys):
            continue
        if old[previous]["image_sha256"] != current[previous]["image_sha256"]:
            continue
        repeated = current[previous]["image_sha256"] == r["image_sha256"]
        times["repeated_picture" if repeated else "new_picture"].append([old[frame]["relay_ms"],r["relay_ms"]])
    timings = {}
    for category, pairs in times.items():
        summary = {"matched_turns":len(pairs)}
        for role, samples in zip(("parent","candidate"),zip(*pairs)):
            ordered = sorted(samples)
            summary[role] = dict(median_ms=round(median(ordered),3),p95_ms=ordered[ceil(.95*len(ordered))-1])
        timings[category] = summary
    return timings


def paired_games(label, day, candidate_first, *, folder=HERE/'mac', identities=IDS,
                 allow_first_floor_pair=False, include_prefix_timings=False):
    options = dict(folder=folder, identities=identities, allow_first_floor_pair=allow_first_floor_pair)
    selected = maze_run(label+'-selected','parent',day,**options)
    candidate = maze_run(label+'-trial','candidate',day,**options)
    return compare_runs(day, candidate_first, selected, candidate, include_prefix_timings=include_prefix_timings)


def compare_runs(day, candidate_first, selected, candidate, *, include_prefix_timings=False):
    a, left, left_files, a_job = selected
    b, right, right_files, b_job = candidate
    earlier, later = (b_job,a_job) if candidate_first else (a_job,b_job)
    assert earlier['end_ns'] <= later['start_ns']
    assert a['seed'] == b['seed'] and a['opening_walls_sha256'] == b['opening_walls_sha256']
    changes = forks(left,right)
    fork = changes['first_changed_reply_on_shared_picture']
    pictures = left_files if candidate_first else right_files
    if fork:
        f = fork['frame']
        pic = pictures[f'fork-{f}.jpg']
        assert sha256(pic).hexdigest() == left[f]['image_sha256'] == right[f]['image_sha256']
        comparisons = {}
        for name,rows in [('selected',left),('candidate',right)]:
            next_frame = next((frame for frame in rows if frame > f),None)
            comparisons[name] = {
                'action':[rows[f]['tool'],rows[f]['params']],
                'next_receipt':rows[next_frame]['previous'] if next_frame is not None else None}
        fork['actions'] = comparisons
        if left[f].get('maze_tiles') and right[f].get('maze_tiles'):
            board, hud = read_picture(BytesIO(pic))
            fork['reread_hud'] = hud
            fork['pictured_board_agrees'] = board == left[f]['maze_tiles'] == right[f]['maze_tiles']
            assert fork['pictured_board_agrees'] and hud == left[f]['hud'] == right[f]['hud']
            fork['next_room'] = dict(selected=next_room(left,left_files,f), candidate=next_room(right,right_files,f))
        fork['jpeg_sha256'] = sha256(pic).hexdigest()
    else:
        assert not any(name.startswith('fork-') for name in pictures)
    if include_prefix_timings:
        prefix = sorted(right)[:changes['identical_prefix']]
        changes['prefix_relay_ms'] = matched_relay_ms(left, {f:right[f] for f in prefix})
    delta = b['peak']['score'] - a['peak']['score']
    return dict(day=day, first='candidate' if candidate_first else 'selected', selected=a,
                candidate=b, difference=delta, comparison=changes, passed=b['full_and_clean'] and delta>=0)


def mode(host, tag, control=False):
    folder = HERE/host
    if control:
        folder /= 'selected-control'
    baseline,_ = prior['circuit'](prior['ROTATION']/(host+'-trial.tar.xz'),IDS['parent'])
    record,_ = prior['ordinary_mode'](folder,tag,IDS,baseline,selected_control=control)
    return record


def host_circuits(host):
    order = ['ordinary','profiled'] if host=='mac' else ['profiled','ordinary']
    modes = {tag: mode(host,tag) for tag in order}
    jobs = [json.loads((HERE/host/(tag+'.job.json')).read_bytes()) for tag in order]
    assert jobs[0]['end_ns'] <= jobs[1]['start_ns']
    fail = next((tag for tag in order if not modes[tag]['passed']),None)
    result = dict(modes=modes,passed=fail is None)
    if fail:
        result['installed_diagnostic'] = dict(mode=fail,result=mode(host,fail,control=True))
    return result


def check(initial_only=False):
    layouts = {label:pair(label) for label in ('october','february')}
    assert len({p['selected']['opening_walls_sha256'] for p in layouts.values()}) == len(layouts)
    slots = ['october-selected','october-trial','february-trial','february-selected','ordinary','profiled']
    jobs = [json.loads((HERE/'mac'/(slot+'.job.json')).read_bytes()) for slot in slots]
    assert all(a['end_ns'] <= b['start_ns'] for a,b in pairwise(jobs))
    circuits = {host:host_circuits(host) for host in ('mac','linux')}
    allowed = all(p['passed'] for p in layouts.values()) and all(c['passed'] for c in circuits.values())
    result = dict(identities={k:IDS[k] for k in ('parent','candidate')},layouts=layouts,circuits=circuits,
                  eligible_for_final_holdout=allowed)
    if initial_only:
        return result
    if allowed:
        result['final_holdout'] = pair('holdout')
    result['eligible_for_save_checks'] = allowed and result.get('final_holdout',{}).get('passed',False)
    return result


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    sub=parser.add_subparsers(dest='command')
    sub.add_parser('initial',help='Evaluate the two unseen boards and four starter circuits.')
    one=sub.add_parser('pair')
    one.add_argument('label',choices=('october','february','holdout'))
    circuit=sub.add_parser('mode')
    circuit.add_argument('host',choices=('mac','linux'))
    circuit.add_argument('tag',choices=('ordinary','profiled'))
    circuit.add_argument('--control',action='store_true')
    opts=parser.parse_args()
    if opts.command=='pair':
        value=pair(opts.label)
    elif opts.command=='mode':
        value=mode(opts.host,opts.tag,opts.control)
    elif opts.command=='initial':
        value=check(initial_only=True)
    else:
        value=check()
    print(json.dumps(value,indent=2))
