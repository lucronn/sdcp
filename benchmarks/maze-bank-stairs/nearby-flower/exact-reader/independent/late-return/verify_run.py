"""Reconcile the registered branch from original game records and delivered JPEGs."""
from collections import deque
from hashlib import sha256
from io import BytesIO
from itertools import pairwise
import json
from pathlib import Path
import sys
import tarfile

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[4]
sys.path.insert(0, str(BENCH / 'maze-exits'))
from maze_pixels import counters, printed_date, read_picture, stationary_exit_charge, walking_distances


def load_archive(path):
    with tarfile.open(path) as archive:
        return {f.name:archive.extractfile(f).read() for f in archive if f.isfile()}


def check_game(files, identity, minutes, day='2026-11-11'):
    run = json.loads(files['practice.json'])
    assert (run['notebook_sha256'], run['minutes'], run['game'], run['practice_date']) == (
        identity, minutes, 'blarglike', day)
    detail, = json.loads(files['gga_run_details.json'])['per_game_results']
    assert detail['game_id']=='blarglike' and detail['status']=='ok' and detail['seed']==run['seed']
    rows = [json.loads(line) for line in files['turns.jsonl'].splitlines()]
    assert len(rows) == run['steps'] == detail['steps']
    served = json.loads(files['served.json'])
    assert served['agent'] == run['source_sha256']
    if 'notebook' in served:
        assert served['notebook'] == identity
    grid = {r['frame']:r for r in rows}
    assert list(grid) == sorted(set(grid)) and len(rows)==len(grid)
    assert all(r['fps']==20 and r['grid_frames']==4 and r['frame']%4==0 for r in rows)
    opening = run['opening_layout']
    for f, advertised in zip(opening['frames'], opening['images'], strict=True):
        pic = files[f'opening/{f:05d}.jpg']
        assert sha256(pic).hexdigest() == advertised == grid[f]['image_sha256']
        assert printed_date(BytesIO(pic)) == opening['pictured_date'] == run['practice_date']
        board, hud = read_picture(BytesIO(pic))
        assert hud['floor']==1 and ''.join('#' if c=='#' else '.' for c in board) == opening['walls']
    return run, grid


def checked_point(files, point, rows):
    jpeg = files[point['image']]
    assert sha256(jpeg).hexdigest() == point['sha256'] == rows[point['frame']]['image_sha256']
    with Image.open(BytesIO(jpeg)) as image:
        hud = counters(image.convert('RGB'))
    assert hud == rows[point['frame']]['hud'] == {k:point[k] for k in hud}
    return dict(frame=point['frame'], **hud)


def distances(board, start):
    found, queue = {start:0}, deque([start])
    while queue:
        i = queue.popleft()
        for diff in (-30,30,-1,1):
            j = i + diff
            if (0 <= j < 600 and abs(j%30-i%30)<=1 and board[j] not in '#>' and j not in found):
                found[j] = found[i]+1
                queue.append(j)
    return found


def choice(row):
    return row['tool'], row['params']


def receipt(row, issued):
    ack = row['previous']
    return (ack.get('frame') == row['frame'] and ack.get('tool') == issued['tool'] and ack.get('ok') is True
            and not any(ack.get(k) for k in ('error','notice','dropped','replaced')))


def verify():
    parent_files = load_archive(HERE.parent/'mac/november-trial.tar.xz')
    trial_files = load_archive(HERE/'november.tar.xz')
    parent, old = check_game(parent_files,'60f602b23de6fa50508956c14d3b3cd02a1b34175a3beaa9e8f4fa1837fdb393',10)
    trial, new = check_game(trial_files,'d75ba46360e9e25acdd80a11180e87db208ee033048ff905ecc7fd5159ca6ddd',3)
    job = json.loads((HERE/'november.job.json').read_bytes())
    assert job['exit']==0 and job['end_ns']>job['start_ns'] and job['notebook']==trial['notebook_sha256']
    assert parent['seed']==trial['seed'] and parent['opening_layout']['walls']==trial['opening_layout']['walls']
    output, = pl.read_parquet(BytesIO(trial_files['submission.parquet'])).to_dicts()
    assert output['game_id'] == 'blarglike' and output['score'] == trial['gateway_row']['score']
    slots = range(4,3600,4)
    missing = sorted(set(slots)-new.keys())
    assert trial['game_s']==180 and all(f in slots for f in new)
    bad = sum(not receipt(b,a) for a,b in pairwise(new.values()))
    errors = sum(bool(r.get('agent_error')) for r in new.values())
    assert errors == trial['agent_errors']
    fork = next(f for f in slots if not (f in old and f in new
                and old[f]['image_sha256']==new[f]['image_sha256'] and choice(old[f])==choice(new[f])))
    common = fork in old and fork in new and old[fork]['image_sha256']==new[fork]['image_sha256']
    assert common and choice(old[fork]) != choice(new[fork]), 'first difference is a gap or a different input'
    trace = []
    for path, pic in sorted(trial_files.items()):
        if not path.startswith('branch-') or not path.endswith('.jpg'): continue
        frame = int(Path(path).stem.split('-')[1])
        assert sha256(pic).hexdigest() == new[frame]['image_sha256']
        if frame < 1948 or frame > 2052: continue
        board, hud = read_picture(BytesIO(pic))
        assert hud == new[frame]['hud']
        measured = new[frame]['maze_tiles']
        assert measured and board.index('@')==measured.index('@')
        assert [k for k,c in enumerate(board) if c=='b']==[k for k,c in enumerate(measured) if c=='b']
        trace.append((frame, board, hud))
    branch_board, branch_hud = read_picture(BytesIO(trial_files[f'branch-{fork}.jpg']))
    initial = distances(branch_board,branch_board.index('@'))
    steps, target = min((initial[t],t) for t,c in enumerate(branch_board) if c=='b' and t in initial)
    trace.sort()
    actions = [dict(frame=f, arrow=new[f]['key'], charge=h['battery'],
                    steps_to_original_battery=distances(b,b.index('@')).get(target))
               for f,b,h in trace if f>=fork and new[f]['tool']=='press_key' and b[target]=='b']
    pickup = next((dict(frame=f, before_charge=ph['battery'], after_charge=h['battery'], nutrients=h['nutrients'])
                   for (p,pb,ph),(f,b,h) in pairwise(trace)
                   if p>=fork and pb[target]=='b' and b[target]=='@' and ph['floor']==h['floor']
                   and ph['nutrients']==h['nutrients'] and h['battery']==ph['battery']+5), None)
    if pickup:
        landing, = [b for f,b,h in trace if f==pickup['frame']]
        pickup['stairs_distance'] = walking_distances(landing)['stairs']
        pickup['next_battery_distance'] = walking_distances(landing)['battery']
        pickup['minimum_exit_charge'] = next(q for q in range(1,51)
                                             if stationary_exit_charge(landing.replace('f','.'),q)>=0)
    priced = []
    for f,row in new.items():
        h, board = row.get('hud'), row.get('maze_tiles')
        if (f>=fork or not h or h['floor']!=branch_hud['floor'] or not board or row['tool']!='press_key'
                or h['score']!=h['floor']*h['nutrients']):
            continue
        assert old[f]['maze_tiles']==board and old[f]['image_sha256']==row['image_sha256']
        priced.append(dict(frame=f, key=row['key'], charge=h['battery'], stairs=walking_distances(board)['stairs'],
                           reserve=stationary_exit_charge(board.replace('f','.'),h['battery'])))
    last_positive = next((i for i in reversed(range(len(priced))) if priced[i]['reserve']>0),None)
    earlier = priced[last_positive:last_positive+3] if last_positive is not None else []
    life, control = trial['maze_attempts'][0], parent['maze_attempts'][0]
    peak, old_peak = checked_point(trial_files,life['peak'],new), checked_point(parent_files,control['peak'],old)
    old_end = checked_point(parent_files,control['depletion'],old)
    new_end = checked_point(trial_files,life['depletion'],new) if life['depletion'] else None
    end = new_end['frame'] if new_end else max(new)
    crossing = next((t for t in trial['floor_transitions'] if t['old_floor']==13 and t['new_floor']==14 and t['first_new_frame']<=end),None)
    if crossing:
        assert any((r.get('hud') or {}).get('floor')==14 for f,r in new.items() if crossing['first_new_frame']<=f<=end)
    clean = not (missing or bad or errors or trial['refused'] or trial['dropped'] or trial['wall_capped_s'])
    return dict(date=trial['practice_date'],seed=trial['seed'],game_seconds=trial['game_s'],common_prefix=(fork-4)//4,
                fork=dict(frame=fork,seconds=new[fork]['seconds'],picture=new[fork]['image_sha256'],parent=old[fork]['key'],
                          trial=new[fork]['key'],hud=branch_hud,battery_tile=target,steps=steps),
                approach=actions,pickup=pickup,earlier_exit_choices=earlier,
                first_floor_14=crossing['first_new_frame'] if crossing else None,
                parent_first_life=dict(peak=old_peak,depletion=old_end),trial_first_life=dict(peak=peak,depletion=new_end),
                turns=len(new),scheduled=len(slots),missing=missing,bad_receipts=bad,errors=errors,
                refused=trial['refused'],dropped=trial['dropped'],clean=clean,
                recovery=(fork==1972 and new[fork]['key']=='ArrowUp' and pickup is not None and crossing is not None))


if __name__ == '__main__':
    print(json.dumps(verify(),indent=2))
