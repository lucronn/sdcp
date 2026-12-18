"""Replay independent course controls and reconcile real competition practice results."""
import argparse
import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
from types import SimpleNamespace

from course_trials import make_course, state

HERE = Path(__file__).resolve().parent


def lines(path):
    with gzip.open(path, 'rt') as src:
        return [json.loads(line) for line in src]


def read(path):
    return json.loads(path.read_text())


def courses():
    trials = []
    totals = {name: dict(score=0, completions=0, contact_frames=0) for name in ('base', 'variant')}
    for index in range(12):
        arms = {}
        pictures = []
        for arm in totals:
            log = lines(HERE/'course-runs'/f'{index:02d}-{arm}.jsonl.gz')
            game = make_course(index)
            for frame, digest, tool, params, expected in log:
                assert game.tick == frame and game.hp > 0 and frame < 1100 and len(digest) == 64
                assert tool in ('sequence','skip')
                if tool == 'sequence':
                    assert all(set(k['keys']) <= {'ArrowUp','ArrowDown','ArrowLeft','ArrowRight'} for k in params['steps'])
                game.advance(SimpleNamespace(tool=tool,params=params))
                assert state(game) == expected
            assert game.tick == 1100 or game.hp == 0
            totals[arm]['score'] += game.score
            totals[arm]['completions'] += int(game.tick == 1100)
            totals[arm]['contact_frames'] += game.hits
            arms[arm] = dict(score=game.score, frames=game.tick, contact_frames=game.hits, pickups=game.potions)
            pictures.append(log)
        first = None
        for a,b in zip(*pictures):
            assert a[:2] == b[:2]
            if a[2:4] != b[2:4]:
                first = a[0]
                break
        trials.append(dict(seed=game.seed, **arms, first_changed_decision=first))
    return dict(totals=totals, trials=trials, wins=sum(x['variant']['score']>x['base']['score'] for x in trials))


def public_arm(path, seconds, hashes):
    from race_score import RaceScores, read_race_score, summarize_racing_line
    from road_pixels import track_image
    from submission_output import audit_file

    p = read(path/'practice.json')
    assert p['game'] == 'off_line' and p['practice_date'] == '2026-11-03'
    assert p['notebook_sha256'] == hashes['notebook'] and p['source_sha256'] == hashes['agent']
    assert p['game_s'] == seconds and p['wall_capped_s'] is None
    assert p['refused'] == p['dropped'] == p['agent_errors'] == 0
    turns = lines(path/'turns.jsonl.gz')
    assert [x['frame'] for x in turns] == list(range(4, 20*seconds, 4))
    assert p['steps'] == len(turns) and p['decision_grid']['unobserved_points'] == 0
    assert all(x['grid_frames']==4 and 'agent_error' not in x and len(x['image_sha256'])==64 for x in turns)
    for before, after in zip(turns, turns[1:]):
        reply = after['previous']
        assert reply['ok'] and not reply['error'] and reply['tool'] == before['tool']
        assert reply['frame'] == after['frame']
    scores = RaceScores()
    for x in turns:
        scores.observe(x['frame'], x['race_screen'], x['race_score'])
    assert scores.summary() == p['racing']
    line = summarize_racing_line(turns)
    assert line == p['racing_line'] and line['green_fraction'] is not None
    peak = p['practice_score']['picture']
    assert scores.peak['score'] == p['practice_score']['value'] == peak['score']
    photo = (path/peak['image']).read_bytes()
    assert sha256(photo).hexdigest() == peak['sha256'] == turns[peak['frame']//4-1]['image_sha256']
    assert read_race_score(track_image(photo)) == (peak['screen'], peak['score'])
    for x in turns:
        if x['seconds'] > 12:
            break
        original = (path/'opening'/f'{x["frame"]:05d}.jpg').read_bytes()
        assert sha256(original).hexdigest() == x['image_sha256']
    official = audit_file(path/'submission.parquet')['rows']
    assert official == [dict(game_id='off_line', score=0.0, reading='unavailable', episode_status='ok')]
    assert p['raw_score'] is None and p['gateway_reading'] == 'unavailable'
    return dict(peak=peak['score'], finishes=len(p['racing']['completed_scores']),
                green=line['green'], purple=line['purple'], unread_racing=line['unread_racing'],
                green_fraction=line['green_fraction'],
                decisions=len(turns), gateway_reading=p['gateway_reading']), turns


def pair(root, secs, frozen):
    from race_score import read_race_score, read_racing_line
    from road_pixels import measure, track_image

    result, ledgers = {}, []
    for arm in ('base','variant'):
        result[arm], turns = public_arm(root/arm, secs, frozen[arm])
        ledgers.append(turns)
    # Establish the common prefix from actual picture bytes, returned programs and receipts.
    first = None
    for i,(a,b) in enumerate(zip(*ledgers)):
        assert a['image_sha256'] == b['image_sha256']
        if (a['tool'],a['params']) != (b['tool'],b['params']):
            assert i+1 < len(ledgers[0])
            first = {'frame':a['frame'],'seconds':a['seconds'],'image_sha256':a['image_sha256'],
                     'base':[a['tool'],a['params']],'variant':[b['tool'],b['params']],
                     'receipt_frames':[rows[i+1]['previous']['frame'] for rows in ledgers]}
            break
    result['first_difference'] = first
    if first and 8 <= first['frame'] <= 220:
        closeup = []
        for f in range(first['frame']-4, first['frame']+21, 4):
            entry = {'frame':f}
            for arm,rows in zip(('base','variant'),ledgers):
                data = (root/arm/'opening'/f'{f:05d}.jpg').read_bytes()
                row = rows[f//4-1]
                assert sha256(data).hexdigest() == row['image_sha256']
                board = track_image(data)
                screen, score = read_race_score(board)
                stripe = read_racing_line(board)
                assert (screen,score,stripe) == (row['race_screen'],row['race_score'],row['race_line'])
                car = measure(data)['car']
                entry[arm] = dict(score=score,stripe=stripe,car=car)
            closeup.append(entry)
        result['pictured_controls'] = closeup
    return result


def verify(bench, *, short_only=False):
    for folder in ('four-games','submission-output','.'):
        sys.path.insert(0,str(bench/folder))
    frozen = read(HERE/'frozen.json')
    independent = courses()
    short = pair(HERE/'races/short', 120, frozen)
    a,b = short['base'],short['variant']
    ta,tb = (independent['totals'][n] for n in ('base','variant'))
    qualified = (short['first_difference'] is not None and b['peak'] > a['peak']
                 and b['green_fraction'] > a['green_fraction'] and b['finishes'] <= a['finishes']
                 and tb['completions'] >= ta['completions'] and tb['score'] >= ta['score'])
    report = dict(courses=independent, short=short, full_duration_required=qualified)
    if short_only:
        return report
    report['selected'] = 'base'
    if qualified:
        long = pair(HERE/'races/full', 600, frozen)
        a,b = long['base'],long['variant']
        report['full'] = long
        report['short_run_repeat'] = {}
        report['minute_scores'] = {}
        for arm in ('base','variant'):
            full_rows = lines(HERE/'races/full'/arm/'turns.jsonl.gz')
            short_rows = lines(HERE/'races/short'/arm/'turns.jsonl.gz')
            pairs = list(zip(short_rows, full_rows))
            assert all(x['frame'] == y['frame'] for x,y in pairs)
            report['short_run_repeat'][arm] = dict(decisions=len(pairs),
                matching_jpegs=sum(x['image_sha256']==y['image_sha256'] for x,y in pairs),
                matching_programs=sum((x['tool'],x['params'])==(y['tool'],y['params']) for x,y in pairs))
            # The final callback comes 0.2 s before a ten-minute run ends.
            report['minute_scores'][arm] = [dict(frame=t['frame'],seconds=t['seconds'],
                screen=t['race_screen'],score=t['race_score']) for t in full_rows
                if t['frame']%1200 == 0 or t is full_rows[-1]]
        if b['peak'] >= a['peak'] and b['finishes'] <= a['finishes']:
            report['selected'] = 'variant'
    from circuit_check import compare
    report['candidate_smoke'] = compare(HERE/'circuits',frozen['variant'])
    return report


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--benchmarks',type=Path,default=HERE.parent)
    parser.add_argument('--short-only', action='store_true')
    args = parser.parse_args()
    print(json.dumps(verify(args.benchmarks.resolve(), short_only=args.short_only),indent=2))
