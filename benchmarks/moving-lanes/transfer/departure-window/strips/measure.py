"""Blind moving-strip reconstruction against visible references from organizer cameras."""
import argparse
from collections import Counter
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import numpy as np

from reader import Strip, recover


def bits(array):
    return int.from_bytes(np.packbits(array, bitorder='little').tobytes(), 'little')


def band(left, width):
    return ((1 << width) - 1) << left


def masks(values, mask):
    return [x for x in range(mask.bit_length()) if (values & mask) >> x & 1]


def camera(game, required):
    from moving_lanes import PaintedCourt, half_image
    packets = json.loads((game/'pictures.json').read_bytes())
    court = None
    for p in packets:
        tick = p['frame']
        if court and tick not in required:
            continue
        def read(key):
            data = (game/'pictures'/(key+'.jpg')).read_bytes()
            if sha256(data).hexdigest() != key:
                raise ValueError('Camera does not match the observation')
            return half_image(data)
        current = read(p['image'])
        if court is None:
            court = PaintedCourt.calibrate(read(p['recent'][0][1]),current)
        if court and tick in required:
            board = court.read(current)
            if board is not None:
                yield tick, p['image'], board


def tally(actual, mask, foreground, background):
    if foreground & background or (foreground | background) & ~mask:
        raise ValueError('Conflicting or out-of-window results')
    unknown = mask & ~(foreground | background)
    return dict(true_foreground=(actual & foreground).bit_count(),
                false_foreground=(~actual & foreground).bit_count(),
                true_background=(~actual & background).bit_count(),
                false_background=(actual & background).bit_count(),
                unknown_foreground=(actual & unknown).bit_count(),
                unknown_background=(~actual & unknown).bit_count())


def sample(board, row, seconds):
    return Strip(seconds,board.width,bits(board.strips[row]),bits(board.visible[row]))


def test_camera(game):
    ticks = set(range(80,1800,80))
    required = {tick - offset for tick in ticks for offset in range(0,17,4)}
    frames = {t:(key,b) for t,key,b in camera(game,required)}
    records = []
    for tick in sorted(ticks & frames.keys()):
        key, board = frames[tick]
        size = round(board.pitch * .72)
        for row in range(1,4):
            current = sample(board,row,tick/20)
            past = [sample(frames[t][1],row,t/20) for t in range(tick-16,tick,4) if t in frames]
            for tenth in range(1,10):
                left = round(board.width*tenth/10 - size/2)
                mask = band(left,size)
                if current.visible & mask != mask:
                    continue
                hidden = current.hide(mask)
                foreground, background, _ = recover(hidden,past,mask,round(board.pitch*1.5))
                flanks = (1 << (left-1)) | (1 << (left+size))
                old = mask if hidden.visible & hidden.marks & flanks == flanks else 0
                actual = current.marks & mask  # The withheld labels only enter the scorer here.
                records.append(dict(frame=tick,jpeg=key,row=row,left=left,width=size,
                                    actual=actual >> left,foreground=foreground >> left,
                                    background=background >> left,old=old >> left))
    observed = {p['frame'] for p in json.loads((game/'pictures.json').read_bytes())}
    eligible = ticks & frames.keys()
    coverage = dict(scheduled_frames=len(ticks),missing_frames=sorted(ticks-observed),
                    unreadable_frames=sorted((ticks & observed) - eligible),
                    eligible_frames=len(eligible),originally_occluded_windows=27*len(eligible)-len(records))
    return records,coverage


def summarize(rows):
    totals = {group:{name:Counter() for name in ('flanks','history')} for group in ('all','mixed')}
    for case in rows:
        mask = (1 << case['width']) - 1
        actual = case['actual']
        for group in (('all','mixed') if 0 < actual < mask else ('all',)):
            totals[group]['flanks'].update(tally(actual,mask,case['old'],mask & ~case['old']))
            totals[group]['history'].update(tally(actual,mask,case['foreground'],case['background']))
    mixed = sum(0 < r['actual'] < (1 << r['width'])-1 for r in rows)
    return dict(windows=len(rows),mixed_windows=mixed,totals=totals)


def check(result):
    all_counts = result['totals']['all']['history']
    mixed = result['totals']['mixed']['history']
    known = lambda c: sum(c[k] for k in ('true_foreground','true_background','false_foreground','false_background'))
    reported = known(all_counts)
    accuracy = (all_counts['true_foreground']+all_counts['true_background'])/reported if reported else 0
    positives = all_counts['true_foreground']+all_counts['false_foreground']
    wrong = all_counts['false_foreground']/positives if positives else 1
    coverage = known(mixed)/sum(mixed.values()) if sum(mixed.values()) else 0
    net = mixed['true_foreground'] - result['totals']['mixed']['flanks']['true_foreground']
    return dict(accuracy=accuracy,false_foreground_fraction=wrong,mixed_coverage=coverage,
                extra_correct_foreground_on_mixed=net,passed=result['mixed_windows']>=75
                and accuracy>=.995 and wrong<=.001 and coverage>=.5 and net>0)


def historical(game):
    frames = {t:(k,b) for t,k,b in camera(game,set(range(1132,1149,4)))}
    key, board = frames[1148]
    current = sample(board,board.row,1148/20)
    mask = band(0,board.width) & ~current.visible
    past = [sample(b,board.row,t/20) for t,(_,b) in frames.items() if t<1148]
    fg,bg,shifts = recover(current.hide(mask),past,mask,round(board.pitch*1.5))
    return dict(jpeg=key,frame=1148,left=board.left,top=board.top,pitch=board.pitch,
                hidden=masks(mask,mask),foreground=masks(fg,mask),background=masks(bg,mask),
                unknown=masks(mask & ~(fg|bg),mask),sources=shifts)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('participant_source','panel_root','output'):
        cli.add_argument(name,type=Path)
    cli.add_argument('--historic',action='store_true')
    args = cli.parse_args()
    sys.path.insert(0,str(args.participant_source.resolve()))
    if args.historic:
        result = historical(args.panel_root)
    else:
        outcomes = {n:test_camera(args.panel_root/n/'cameras/release') for n in ('january','february','march')}
        rows = {n:r for n,(r,_) in outcomes.items()}
        merged = summarize([r for cases in rows.values() for r in cases])
        archive = args.output.with_suffix('.windows.json.gz')
        archive.write_bytes(gzip.compress(json.dumps(rows,separators=(',',':')).encode(),mtime=0))
        result = dict(courses={n:{**summarize(r),**coverage} for n,(r,coverage) in outcomes.items()},total=merged,
                      checks=check(merged),window_records_sha256=sha256(archive.read_bytes()).hexdigest())
    args.output.write_text(json.dumps(result,indent=2)+'\n')
