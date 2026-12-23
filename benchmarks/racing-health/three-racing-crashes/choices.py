"""Identify the first shared change at each approach, plus the earlier shared decisions."""
import argparse
import json
from pathlib import Path
from trace import HERE, read

NAMES = {'early40':40,'early268':268,'early340':340,'early344':344,
         'life1':672,'life2':1436,'life3':2200}
KEYS = ([],['ArrowLeft'],['ArrowRight'],['ArrowUp'],['ArrowDown'])


def measure(rows):
    by_frame = {row['frame']:row for row in rows}
    starts = [row['frame'] for i,row in enumerate(rows) if row['scene']=='racing' and (i==0 or rows[i-1]['scene']!='racing')]
    assert starts == [12,776,1540,2300]
    completed = starts[:3]
    shared = []
    for offset in range(0, min(b-a for a,b in zip(starts,starts[1:])),4):
        triplet = [by_frame[start+offset] for start in completed]
        if all('moves' in r and r['moves'] != r['full_price'] for r in triplet):
            shared.append(offset)
    assert shared == [28,256,328,332,660,664]
    selected = {name:by_frame[tick] for name,tick in NAMES.items()}
    assert all(selected[name]['full_price']==[0,4,1,1] for name in ('life1','life2','life3'))
    windows = []
    for start in completed:
        windows.append([by_frame[start+k] for k in range(644,705,4)])
    return dict(starts=starts,shared_offsets=shared,targets=selected,approaches=windows)


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('trace',type=Path)
    p.add_argument('--check',action='store_true')
    args=p.parse_args()
    result=measure(read(args.trace))
    out=HERE/'choices.json'
    if args.check:
        assert read(out)==result
    else:
        out.write_text(json.dumps(result,indent=2)+'\n')
