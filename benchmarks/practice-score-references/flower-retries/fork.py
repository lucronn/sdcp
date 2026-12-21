"""Locate the first different reply and check the harvest routes visible from the earlier attempt."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import tarfile

from score import CASES, HERE, compare, control, read, unpack, write


ARROWS = {'ArrowUp':-30,'ArrowDown':30,'ArrowLeft':-1,'ArrowRight':1}


def opening_moves(rows, first_frame, floor):
    moves = []
    for row in rows:
        board, hud = row.get('maze_tiles'), row.get('hud')
        if row['frame'] < first_frame or not board or not hud:
            continue
        if hud['floor'] != floor:
            if moves:
                break
            continue
        if moves and hud['nutrients'] != moves[0]['hud']['nutrients']:
            break
        state = board.index('@'), hud['battery']
        if moves and (moves[-1]['maze_tiles'].index('@'), moves[-1]['hud']['battery']) == state:
            continue
        moves.append(row)
    return moves


def flower_cells(row):
    return tuple(i for i,c in enumerate(row['maze_tiles']) if c=='f')


def opportunities(board, fuel, history):
    """Exhaust the walking prefixes; each harvest must start next to a previously pictured flower."""
    origin = board.index('@')
    answers = {}
    for first in ARROWS:
        paths = {origin: ()}
        result = None
        for depth, pictured in enumerate(history[:fuel]):
            new = {}
            for at, path in paths.items():
                for key,delta in ARROWS.items():
                    if depth == 0 and key != first:
                        continue
                    dest=at+delta
                    if not 0<=dest<len(board) or abs(dest%30-at%30)>1 or board[dest] in 'b>':
                        continue
                    if board[dest]=='#':
                        dest=at
                    if dest in pictured:
                        result=dict(moves=list(path+(key,)),catch_cell=dest,standing_at=at)
                        break
                    new.setdefault(dest,path+(key,))
                if result:
                    break
            if result:
                break
            paths=new
        answers[first]=result
    return answers


def after_fork(rows, fork, floor):
    food = fork['hud']['nutrients']
    for row in rows:
        h=row.get('hud')
        if row['frame'] <= fork['frame'] or not h or h['floor']!=floor:
            continue
        if h['nutrients']>food or h['battery']==0:
            return dict(frame=row['frame'],seconds=row['seconds'],hud=h,sha256=row['image_sha256'],
                        event='harvest' if h['nutrients']>food else 'depletion')
    raise AssertionError('No observed harvest or depletion after the fork')


def result(selected, candidate):
    rows,receipt=selected
    new,_=candidate
    difference = compare(rows,new)
    frame=difference['first_different_control']
    fork,trial=rows[frame//4-1],new[frame//4-1]
    assert difference['matching_prefix']==frame//4-1 and difference['first_different_picture']>frame
    assert fork['image_sha256']==trial['image_sha256'] and fork['maze_tiles']==trial['maze_tiles']
    floor=fork['hud']['floor']
    starts=[a['first_observed_frame'] for a in receipt['maze_attempts'] if a['first_observed_frame']<=frame]
    history=opening_moves(rows,starts[-2],floor)
    retry=opening_moves(rows,starts[-1],floor)
    index=next(i for i,r in enumerate(retry) if r['frame']==frame)
    assert history[-1]['frame']<starts[-1]
    assert [flower_cells(r) for r in history[:index+1]]==[flower_cells(r) for r in retry[:index+1]]
    choices=opportunities(fork['maze_tiles'],fork['hud']['battery'],[flower_cells(r) for r in history[index:]])
    return dict(frame=frame,seconds=fork['seconds'],floor=floor,charge=fork['hud']['battery'],
                same_prior_pictures_and_controls=difference['matching_prefix'], first_new_picture=difference['first_different_picture'],
                before_key=control(fork)[1]['key'], after_key=control(trial)[1]['key'], common_picture=fork['image_sha256'],
                earlier=[dict(frame=r['frame'],seconds=r['seconds'],flowers=flower_cells(r),
                              player=r['maze_tiles'].index('@'),sha256=r['image_sha256']) for r in history],
                matched_retry_frames=[r['frame'] for r in retry[:index+1]],historical_opportunities=choices,
                selected_outcome=after_fork(rows,fork,floor), candidate_outcome=after_fork(new,trial,floor))


def inputs(root):
    return list(map(json.loads,(root/'turns.jsonl').read_text().splitlines())),read(root/'practice.json')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write',action='store_true')
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        roots=[Path(tmp)/case for case in ('selected','candidate')]
        for root in roots:
            unpack(CASES[root.name][0],root)
        data=result(*map(inputs,roots))
    # Use JSON lists across the portable on-disk boundary.
    data=json.loads(json.dumps(data))
    if args.write:
        write(HERE/'fork.json',data)
    else:
        assert data==read(HERE/'fork.json')
    print(data['frame'],data['before_key'],data['selected_outcome'],data['after_key'],data['candidate_outcome'])
