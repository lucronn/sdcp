"""Check notebook identity, score pictures and every scheduled decision in the maze comparison."""
import argparse
from contextlib import ExitStack
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile
from tempfile import TemporaryDirectory

import polars as pl


HERE = Path(__file__).resolve().parent
CASES = {
    'selected': (HERE.parent/'september-maze.tar.xz', 'selected', '2026-09-14', 600),
    'candidate': (HERE/'trial.tar.xz', 'candidate', '2026-09-14', 600),
    'other_selected': (HERE/'other-control.tar.xz', 'selected', '2026-09-15', 120),
    'other_candidate': (HERE/'other-trial.tar.xz', 'candidate', '2026-09-15', 120),
    'control_camera': (HERE/'control-camera.tar.xz', 'selected', '2026-09-14', 135),
}


def read(path):
    return json.loads(path.read_bytes())


def write(path, obj):
    path.write_text(json.dumps(obj,indent=2)+'\n')


def unpack(archive, root):
    with tarfile.open(archive) as bundle:
        bundle.extractall(root, filter='data')


def control(turn):
    return turn['tool'],turn['params']


def compare(first, second):
    n = min(len(first), len(second))
    assert [r['frame'] for r in first[:n]] == [r['frame'] for r in second[:n]]
    different_pictures, different_controls = [], []
    for a,b in zip(first,second):
        if a['image_sha256'] != b['image_sha256']:
            different_pictures.append(a['frame'])
        if control(a) != control(b):
            different_controls.append(a['frame'])
    earliest = min(different_controls[:1]+different_pictures[:1], default=None)
    return dict(compared=n, matching_prefix=n if earliest is None else earliest//4-1,
                matching_pictures=n-len(different_pictures), matching_controls=n-len(different_controls),
                first_different_picture=next(iter(different_pictures),None),
                first_different_control=next(iter(different_controls),None))


def score(root, digest, day, duration):
    from dungeon_movement import pictured_hud
    from practice_notebook import pictured_daily_date

    result = read(root/'practice.json')
    gateway, = read(root/'gga_run_details.json')['per_game_results']
    parquet, = pl.read_parquet(root/'submission.parquet').to_dicts()
    assert result['notebook_sha256'] == digest and result['practice_date'] == day
    assert gateway['status'] == 'ok' and gateway['score'] == result['raw_score'] is None
    assert parquet == result['gateway_row'] == {'game_id':'blarglike','score':0.0}
    assert gateway['render_stats']['game_s'] == result['game_s'] == duration
    assert not any(result[k] for k in ('agent_errors','dropped','refused','wall_capped_s'))
    rows = list(map(json.loads,(root/'turns.jsonl').read_text().splitlines()))
    frames = {r['frame']:r for r in rows}
    assert list(frames) == list(range(4, int(duration*20), 4))
    assert len(rows) == len(frames) == result['steps'] == gateway['cadence_stats']['replies']
    attempts, max_floor = [], 0
    for i, attempt in enumerate(result['maze_attempts']):
        peak, end = attempt.get('peak'), attempt.get('depletion')
        for field in ('opening','peak','depletion'):
            photo = attempt.get(field)
            if not photo:
                continue
            data = (root/photo['image']).read_bytes()
            assert sha256(data).hexdigest() == photo['sha256'] == frames[photo['frame']]['image_sha256']
            actual = pictured_hud(data)
            assert actual == {k:photo[k] for k in ('battery','floor','nutrients','score')}
            if field == 'opening' and i == 0:
                assert pictured_daily_date(data) == day
            if field == 'depletion':
                assert actual['battery'] == 0
        bounds = result['maze_attempts']
        stop = bounds[i+1]['first_observed_frame'] if i+1 < len(bounds) else rows[-1]['frame']+4
        entry = next((r for r in rows if attempt['first_observed_frame'] <= r['frame'] < stop
                      and r.get('maze_tiles') and (r.get('hud') or {}).get('floor') == 7), None)
        attempts.append(dict(attempt=attempt['ordinal'], score=peak['score'] if peak else None,
                             peak_floor=peak['floor'] if peak else None, peak_s=peak['seconds'] if peak else None,
                             floor_seven_entry={k:entry['hud'][k] for k in ('battery','nutrients')} if entry else None,
                             depleted_floor=end['floor'] if end else None, depleted_s=end['seconds'] if end else None))
    best = max(t['score'] for t in attempts if t['score'] is not None)
    valid = [r for r in rows if r.get('maze_tiles') and r.get('hud')
             and r['hud']['score'] == r['hud']['floor']*r['hud']['nutrients']]
    assert best == max(r['hud']['score'] for r in valid) == result['practice_score']['value']
    for a,b in zip(valid,valid[1:]):
        if a['frame']+4==b['frame'] and a['hud']['floor']==b['hud']['floor']:
            max_floor=max(max_floor,a['hud']['floor'])
    return dict(notebook=digest,date=day,game_s=duration,decisions=len(rows),best_score=best,
                highest_confirmed_floor=max_floor, floor_seven_depletions=sum(a['depleted_floor']==7 for a in attempts),
                attempts=attempts,raw_gateway=gateway['score'],parquet=parquet['score']),rows


def measure(source):
    sys.path.insert(0,str(source.resolve()))
    identities = read(HERE/'identity.json')
    scores, observations = {}, {}
    with TemporaryDirectory() as tmp:
        for case,(archive,player,day,budget) in CASES.items():
            root=Path(tmp)/case
            unpack(archive,root)
            scores[case], observations[case] = score(root,identities[player],day,budget)
    pairs = {name:compare(observations[a],observations[b]) for name,a,b in [
        ('september_14','selected','candidate'), ('september_15','other_selected','other_candidate'),
        ('control_camera_prefix','selected','control_camera')]}
    control,candidate = scores['selected'],scores['candidate']
    gates = dict(reached_floor_eight=candidate['highest_confirmed_floor']>=8,
                 improved_score=candidate['best_score']>control['best_score'],
                 fewer_floor_seven_depletions=candidate['floor_seven_depletions']<control['floor_seven_depletions'],
                 independent_score=scores['other_candidate']['best_score']>=scores['other_selected']['best_score'])
    return dict(games=scores,pairs=pairs,maze_gates=gates)


if __name__ == '__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--source', type=Path, required=True)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    result=measure(args.source)
    path=HERE/'results.json'
    if args.write:
        write(path,result)
    else:
        assert result==read(path)
    for name,case in result['games'].items():
        print(name, case['best_score'],'points;',case['decisions'],'decisions;',case['floor_seven_depletions'],'depletions on seven')
    print(result['maze_gates'])
