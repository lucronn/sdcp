"""Measure result-to-input and input-to-empty-board times from the camera and SDK receipts."""
from argparse import ArgumentParser
import json
from pathlib import Path
from statistics import median
from score import HERE, board_layout, read, representatives, report


def timings(root,study):
    results=report(root,study)
    cases={}
    for name in results['cases']:
        folder=root/name
        panels,blanks=representatives(folder,board_layout(study,name))
        turns=[json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
        times=[]
        for i, panel in enumerate(panels):
            clicks=[(j,row) for j,row in enumerate(turns) if row['tool']=='click' and
                    panel['first']<=row['seconds']<=panel['last']]
            if not clicks:
                times.append(dict(first_visible_s=panel['first'],next_round_applied_s=None,
                                  observed_through_s=panel['last']))
                continue
            (j,action),=clicks
            ack=turns[j+1]['previous'] if j+1<len(turns) else None
            if not ack or ack['tool']!='click' or not ack['ok']:
                times.append(dict(first_visible_s=panel['first'],next_round_applied_s=None,
                                  last_issued_s=action['seconds']))
                continue
            applied=ack['run_frame']/turns[j]['fps']
            limit=panels[i+1]['first'] if i+1<len(panels) else turns[-1]['seconds']
            blank=next((t for t in blanks if max(applied,panel['last'])<t<=limit),None)
            times.append(dict(first_visible_s=panel['first'],next_round_applied_s=applied,
                              empty_board_s=blank,visible_to_input_s=round(applied-panel['first'],3),
                              input_to_board_s=None if blank is None else round(blank-applied,3)))
        applied=[t['visible_to_input_s'] for t in times if t.get('next_round_applied_s') is not None]
        renewed=[t['input_to_board_s'] for t in times if t.get('input_to_board_s') is not None]
        cases[name]=dict(rounds=times,median_visible_to_input_s=round(median(applied),3) if applied else None,
                         median_input_to_board_s=round(median(renewed),3) if renewed else None)
    return cases


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('originals',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    args=cli.parse_args()
    print(json.dumps(timings(args.originals,args.study),indent=2))
