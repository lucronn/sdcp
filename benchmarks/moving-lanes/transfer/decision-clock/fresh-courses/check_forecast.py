"""Reconcile a frozen planner forecast with the next confirmed home bay."""
import argparse
import json
from pathlib import Path


def check(root,course):
    path=root/course
    decision=json.loads((path/'forecast.json').read_bytes())
    score=json.loads((path/'trial.json').read_bytes())
    pair=json.loads((path/'comparison.json').read_bytes())
    first=pair['first_difference']
    assert first['frame']==decision['frame'] and first['trial_jpeg']==decision['jpeg']
    assert first['trial']==decision['issued']
    before=[r for r in score['changes'] if r['frame']<=decision['frame']]
    prior=set(before[-1]['bays']) if before else set()
    open_indices=sorted({1,2,3,4,5}-prior)
    bounds=decision['visible_open_bays']
    assert bounds==sorted(bounds) and len(bounds)==len(open_indices)
    projected={i for x in decision['finish_x_after_issued_move']
               for i,(left,right) in zip(open_indices,bounds,strict=True) if left<=x<=right}
    next_change=next(r for r in score['changes'] if r['frame']>decision['frame'])
    predicted=decision['decision_s']*decision['predicted_slots_to_finish_hop']
    observed=(next_change['frame']-decision['frame'])/20
    return dict(frozen_decision=decision,predicted_bays=sorted(projected),
                predicted_seconds_from_decision=round(predicted,3),
                next_confirmed_bays=sorted(set(next_change['bays'])-prior),
                observed_seconds_from_decision=observed,
                next_picture=next_change['jpeg'],next_frame=next_change['frame'])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('games',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    result={course:check(args.games,course) for course in ('january','february')}
    args.output.write_text(json.dumps(result,indent=2)+'\n')
