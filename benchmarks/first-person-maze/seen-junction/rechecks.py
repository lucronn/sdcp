"""Replay the candidate and identify when it returned to a previously photographed heading."""
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import sys

import numpy as np

from measure import HERE, read
from distant_step import journal
from survey_route import trace
from survey_review import command, photo


def field(game, jpeg):
    with photo(game, jpeg) as image:
        return np.asarray(image.crop((200,160,800,680)),dtype=np.int16)


def replay(source, notebook, game):
    if sha256(notebook.read_bytes()).hexdigest() != read(HERE/'builds.json')['trial']['notebook']:
        raise ValueError('Unexpected candidate notebook')
    sys.path.insert(0, str(source))
    from corridor import MazeSurvey
    original = MazeSurvey.explore
    packets,turns,_,frames=journal(game)
    by_frame = {t['frame']: n for n,t in enumerate(turns)}
    saved_frame=None; events=[]; pending=None

    def inspect(s, obs, sight):
        nonlocal pending, saved_frame
        before=s.junction_view
        direction=s.facing
        action=original(s,obs,sight)
        after=s.junction_view
        if before is not None and after is before and s.facing==before[1] and direction!=before[1]:
            start=saved_frame
            pending={'prior_frame':start,'junction':list(s.point),'side_frame':obs.frame,
                     'return_heading':s.facing,'side_heading':direction,'side_edge_open':s.edge(direction) not in s.closed}
            events.append(pending)
        elif pending is not None and before is not None and direction==pending['return_heading']:
            i=by_frame[obs.frame]
            side=pending['side_frame']
            photo_a=field(game,frames[pending['prior_frame']]);photo_b=field(game,frames[obs.frame])
            differences=np.max(np.abs(photo_a-photo_b),axis=2)
            receipts=[t['previous'] for t in turns[by_frame[side]+1:i+1] if t['previous'].get('tool')=='sequence']
            pending.update(return_frame=obs.frame, return_jpeg=frames[obs.frame],
                           prior_jpeg=frames[pending['prior_frame']],side_jpeg=frames[side],
                           acknowledged=any(r.get('ok') is True and not r.get('dropped') and not r.get('replaced')
                                            and side<r['run_frame']<=obs.frame for r in receipts),
                           released=not bool(packets[i]['held'].get('keys')),next_control=command(turns[i]),
                           same_playfield_pixels=int(np.count_nonzero(differences==0)),playfield_pixels=int(differences.size),
                           within_twelve_levels=int(np.count_nonzero(differences<=12)),
                           return_central_depth_widths=float(sight['broad']/s.pitch),
                           edge_open_after_return=s.edge(pending['side_heading']) not in s.closed)
            pending=None
        if after is not None and after is not before:
            saved_frame=obs.frame
        return action

    with patch.object(MazeSurvey,'explore',inspect):
        native=trace(source,notebook,game)
    return {'original_moves_reproduced':native['matching_decisions'],'rechecks':events}


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('source','notebook','game'):
        cli.add_argument(name,type=lambda p:Path(p).resolve())
    args=cli.parse_args()
    print(json.dumps(replay(args.source,args.notebook,args.game),indent=2))
