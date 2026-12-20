"""Reconcile the two registered games with organizer receipts and original score pictures."""
import argparse
from hashlib import sha256
from io import BytesIO
import gzip
import json
from pathlib import Path
import sys
import tarfile

from PIL import Image
import polars as pl

from build import LAST_CHARGE, PARENT, TRIAL

HERE = Path(__file__).resolve().parent
REFERENCE = HERE.parent / 'maze-flower-on-battery-route'
sys.path.insert(0, str(HERE.parent / 'maze-exits'))
from maze_pixels import counters, read_picture, walking_distances

GRID = set(range(4, 12000, 4))
FIELDS = ('battery', 'nutrients', 'floor', 'score')


def hud(row):
    return {key: row[key] for key in FIELDS}


def read_game(archive, identity, date):
    with tarfile.open(archive, 'r|xz') as stream:
        files = {f.name: stream.extractfile(f).read() for f in stream if f.isfile()}
    game = json.loads(files['practice.json'])
    details, = json.loads(files['gga_run_details.json'])['per_game_results']
    served = json.loads(files['served.json'])
    assert served['notebook'] == game['notebook_sha256'] == identity
    assert served['agent'] == game['source_sha256']
    assert game['practice_date'] == date and game['game_s'] == details['elapsed_s'] and game['minutes'] == 10
    assert details['status'] == 'ok'
    capped = game['wall_capped_s']
    if capped is None:
        assert game['game_s'] == 600
    else:
        assert game['game_s'] == capped == details['wall_capped_s'] and 0 < capped < 600
    assert details['seed'] == game['seed']
    rows = [json.loads(line) for line in files['turns.jsonl'].splitlines()]
    turns = {r['frame']: r for r in rows}
    assert list(turns) == sorted(turns) and set(turns) <= GRID
    assert len(turns) == len(rows) == game['steps'] == details['steps']
    assert game['agent_errors'] == sum(bool(r.get('agent_error')) for r in rows)
    assert game['refused'] == details['cadence_stats']['refused'] and game['dropped'] == details['dropped']
    expected = GRID if capped is None else {f for f in GRID if min(turns) <= f <= max(turns)}
    assert len(expected - turns.keys()) == game['decision_grid']['unobserved_points']
    peak = game['displayed_peak']
    with Image.open(BytesIO(files['best.jpg'])) as pic:
        assert counters(pic.convert('RGB')) == hud(peak)
    assert json.loads(files['best.json']) == peak
    assert sha256(files['best.jpg']).hexdigest() == turns[peak['frame']]['image_sha256']
    assert turns[peak['frame']]['hud'] == hud(peak) and peak['score'] == peak['floor'] * peak['nutrients']
    assert max((r.get('hud') or {}).get('score', 0) for r in rows) == peak['score']
    assert pl.read_parquet(BytesIO(files['submission.parquet'])).select('game_id', 'score').to_dicts() == [game['gateway_row']]
    attempts = game.get('maze_attempts')
    depletion = attempts[0]['depletion'] if attempts else None
    entry = None
    if attempts:
        endpoint = depletion['frame'] if depletion else rows[-1]['frame']
        entry = next((r for r in rows if attempts[0]['first_observed_frame'] <= r['frame'] <= endpoint
                      and (r.get('hud') or {}).get('floor') == 54), None)
    if entry and f"junction-{entry['frame']}.jpg" in files:
        image = files[f"junction-{entry['frame']}.jpg"]
        assert sha256(image).hexdigest() == entry['image_sha256']
        board, check = read_picture(BytesIO(image))
        assert check == entry['hud'] and board == entry['maze_tiles']
    return dict(seed=game['seed'], game_seconds=game['game_s'], wall_capped=capped is not None,
                turn_count=len(turns), missing_frames=sorted(expected - turns.keys()),
                errors=game['agent_errors'], refused=game['refused'], dropped=game['dropped'],
                raw_score=details['score'], gateway_row=game['gateway_row'], peak=peak,
                max_floor=max((r.get('hud') or {}).get('floor', 0) for r in rows),
                lives=len(attempts) if attempts else None, first_life_depletion=depletion,
                first_life_floor54=dict(frame=entry['frame'], **entry['hud']) if entry else None), turns, files


def same_reply(a, b):
    return (a['tool'], a['params']) == (b['tool'], b['params'])


def forks(parent, trial):
    common = sorted(parent.keys() & trial.keys())
    shared = [f for f in common if parent[f]['image_sha256'] == trial[f]['image_sha256']]
    def difference(f):
        if f is None:
            return None
        a, b = parent[f], trial[f]
        return dict(frame=f, shared_picture=a['image_sha256'] == b['image_sha256'],
                    parent_key=a['key'], trial_key=b['key'],
                    parent_hud=a.get('hud'), trial_hud=b.get('hud'))
    prefix = 0
    for f in sorted(GRID):
        if f not in parent or f not in trial or parent[f]['image_sha256'] != trial[f]['image_sha256'] or not same_reply(parent[f], trial[f]):
            break
        prefix += 1
    return dict(identical_prefix=prefix, first_reply_difference=difference(next((f for f in common if not same_reply(parent[f],trial[f])),None)),
                first_picture_difference=difference(next((f for f in common if parent[f]['image_sha256'] != trial[f]['image_sha256']),None)),
                first_changed_reply_on_shared_picture=difference(next((f for f in shared if not same_reply(parent[f],trial[f])),None)))


def main(july_only=False):
    old, parent, _ = read_game(REFERENCE / 'current-notebook/route-only/mac/2026-07-23-trial.tar.xz', PARENT, '2026-07-23')
    july, trial, files = read_game(HERE / 'july.tar.xz', TRIAL, '2026-07-23')
    assert old['seed'] == july['seed']
    junctions = []
    for f in (7344, 7944, 8064, 8080):
        filename = f'junction-{f}.jpg'
        if f not in trial or filename not in files:
            continue
        image = files[filename]
        assert sha256(image).hexdigest() == trial[f]['image_sha256']
        board, reading = read_picture(BytesIO(image))
        assert reading == trial[f]['hud'] and board == trial[f]['maze_tiles']
        junctions.append(dict(frame=f, shared_picture=parent[f]['image_sha256'] == trial[f]['image_sha256'],
                              pictured_hud=reading, distances=walking_distances(board),
                              parent_key=parent[f]['key'], trial_key=trial[f]['key'],
                              next_receipt=trial[min(n for n in trial if n > f)]['previous']))
    result = dict(parent=old, july=july, july_comparison=forks(parent,trial), july_junctions=junctions)
    if july_only:
        return result
    april, _, _ = read_game(HERE / 'april.tar.xz', TRIAL, '2026-04-24')
    april_ref = REFERENCE / '2026-04-24'
    baseline = json.loads(gzip.decompress((april_ref / 'run.json.gz').read_bytes()))
    practice = json.loads(gzip.decompress((april_ref / 'practice.json.gz').read_bytes()))
    assert baseline['served'] == practice['notebook_sha256'] and practice['seed'] == april['seed']
    peak = practice['displayed_peak']
    picture = next(r['image_sha256'] for r in baseline['turns'] if r['frame'] == peak['frame'])
    with Image.open(april_ref / 'pictures' / (picture + '.jpg')) as image:
        assert counters(image.convert('RGB')) == hud(peak)
    fixed_july, fixed_turns, _ = read_game(HERE / 'july-last-charge.tar.xz', LAST_CHARGE, '2026-07-23')
    fixed_april, _, _ = read_game(HERE / 'april-last-charge.tar.xz', LAST_CHARGE, '2026-04-24')
    result.update(linux_april=april,april_reference=peak,
                  july_last_charge=fixed_july,linux_april_last_charge=fixed_april,
                  july_two_builds=forks(trial,fixed_turns))
    if april['wall_capped'] or fixed_april['wall_capped']:
        strict, turns_a, _ = read_game(HERE / 'mac-april.tar.xz', TRIAL, '2026-04-24')
        fixed, turns_b, photos = read_game(HERE / 'mac-april-last-charge.tar.xz', LAST_CHARGE, '2026-04-24')
        ref_turns = {r['frame']: r for r in baseline['turns']}
        result.update(mac_april=strict,mac_april_last_charge=fixed,april_two_builds=forks(turns_a,turns_b),
                      april_corrected_vs_reference=forks(ref_turns,turns_b))
        def entrance(turns,floor):
            row = next((r for r in turns.values() if (r.get('hud') or {}).get('floor') == floor),None)
            return dict(frame=row['frame'],seconds=row['seconds'],**row['hud']) if row else None
        result['april_arrivals'] = {str(floor):dict(strict=entrance(turns_a,floor),last_charge=entrance(turns_b,floor))
                                    for floor in (71,72,73,84,85,86)}
        if 9544 in turns_b and 'junction-9544.jpg' in photos:
            image = photos['junction-9544.jpg']
            row = turns_b[9544]
            assert sha256(image).hexdigest() == row['image_sha256']
            board, reading = read_picture(BytesIO(image))
            assert board == row['maze_tiles'] and reading == row['hud']
            result['april_junction'] = dict(frame=9544, hud=reading, distances=walking_distances(board),
                                            shared_picture=9544 in turns_a and turns_a[9544]['image_sha256'] == row['image_sha256'],
                                            strict_key=turns_a.get(9544,{}).get('key'), fixed_key=row['key'])
    return result


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--july', action='store_true', help='Check the first July comparison only.')
    print(json.dumps(main(parser.parse_args().july),indent=2))
