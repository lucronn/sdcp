"""Read the occupied bays and Linux ending in every delivered camera picture."""
import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import records, pair, bay_bounds
from full_game import COURSES, PARENT, TRIAL
from transfer_score import marks


def top(jpeg, read_rows):
    if read_rows:
        part = read_rows(jpeg, 920, 760, 1, 0, 100)
        if part is not None:
            return np.asarray(part)
    with Image.open(BytesIO(jpeg)) as im:
        if im.size != (920,760):
            raise ValueError(f'Unexpected camera size {im.size}')
        return np.asarray(im.crop((0,0,920,100)).convert('RGB'))


def lettering(rgb):
    return np.all(rgb[11:45,344:523] > 225,axis=2)


def read_game(game, course, role, read_rows):
    notebook = PARENT['notebook'] if role == 'release' else TRIAL
    return score_camera(game, COURSES[course], notebook, 10, read_rows)


def score_camera(game, identity, notebook, minutes, read_rows=None):
    run = json.loads((game/'practice.json').read_bytes())
    native, = json.loads((game/'gga_run_details.json').read_bytes())['per_game_results']
    assert (run['practice_date'],run['practice_seed_salt']) == identity
    assert run['notebook_sha256'] == notebook
    assert run['minutes'] == minutes and run['seed'] == native['seed']
    frames, moves, acks = records(game)
    assert len(moves) == native['steps'] == run['steps']
    def original(key):
        data = (game/'pictures'/(key+'.jpg')).read_bytes()
        assert sha256(data).hexdigest() == key
        return data
    labels = {name:lettering(top((HERE.parent/(key+'-ending.jpg')).read_bytes(),None))
              for key,name in [('release','Game Over'),('trial','You Win!')]}
    bounds = bay_bounds(original(frames[min(frames)]))
    prior = final_bays = ()
    prior_text = None
    prev = None
    changes, endings = [], []
    active_text = None
    for f,key in sorted(frames.items()):
        rgb = top(original(key),read_rows)
        r,g,b = rgb[::2,::2].transpose(2,0,1)
        mask = (g>142) & (r<65) & (b<70)
        bays = tuple(sorted({i for x,y,_ in marks(mask) if abs(y-34)<=6
                             for i,(left,right) in enumerate(bounds,1) if left<=x<right}))
        letters = lettering(rgb)
        text = None
        if np.count_nonzero(letters)>250:
            text = 'unrecognized lettering'
            for label,shape in labels.items():
                overlap = np.count_nonzero(letters & shape)/np.count_nonzero(letters | shape)
                if overlap >= .9:
                    text = label
                    break
        if prev == f-1:
            if bays == prior and bays != final_bays:
                final_bays = bays
                changes.append(dict(frame=f,seconds=f/20,bays=list(bays),jpeg=key))
            if text == prior_text and text != active_text:
                active_text = text
                endings.append(dict(text=text or 'no ending visible',first_frame=prev,seconds=prev/20,
                                    first_jpeg=frames[prev],next_jpeg=key))
        prev,prior,prior_text = f,bays,text
    last=max(frames)
    return dict(notebook=run['notebook_sha256'],day=run['practice_date'],salt=run['practice_seed_salt'],
                seed=run['seed'],status=native['status'],game_seconds=run['game_s'],turns=len(moves),
                expected_turns=round(minutes*60*20/4)-1,missing_decisions=run['decision_grid']['unobserved_points'],
                wall_limit_reached=run['wall_capped_s'],pictures=len(frames),drawn=native['picture_stats']['drawn'],
                input_timeouts=native['render_stats']['input_timeouts'],acknowledged=sum(acks),
                expected_acknowledgments=len(acks),refused=run['refused'],dropped=run['dropped'],
                agent_errors=run['agent_errors'],action_errors=native.get('action_errors'),
                numeric_organizer_score=native.get('score'),occupied_bays=final_bays,changes=changes,
                ending=active_text or 'no ending visible',ending_changes=endings,
                first_jpeg=frames[min(frames)],last_jpeg=frames[last],last_frame=last)


def compare(root):
    a,b=(root/role for role in ('release','trial'))
    result=pair(a,b)
    cut=result['first_difference']['frame'] if result['first_difference'] else 11996
    pictures_a,controls_a,_=records(a)
    pictures_b,controls_b,_=records(b)
    result['all_pictures_through_decision']=all(
        tick in pictures_a and pictures_a[tick]==pictures_b.get(tick) for tick in range(1,cut+1))
    result['all_prior_controls']=all(
        tick in controls_a and controls_a[tick]==controls_b.get(tick) for tick in range(4,cut,4))
    result['missing_decision_frames']={
        name:sorted(set(range(4,12000,4))-controls.keys())
        for name,controls in [('release',controls_a),('trial',controls_b)]}
    result['missing_picture_frames']={
        name:sorted(set(range(1,11997))-pictures.keys())
        for name,pictures in [('release',pictures_a),('trial',pictures_b)]}
    return result


if __name__ == '__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('game',type=Path)
    p.add_argument('role',choices=('release','trial','pair'))
    p.add_argument('output',type=Path)
    p.add_argument('--course',choices=COURSES,required=True)
    p.add_argument('--notebook-directory',type=Path,help='Optional released native JPEG row reader')
    args=p.parse_args()
    reader=None
    if args.notebook_directory:
        sys.path.insert(0,str(args.notebook_directory.resolve()))
        from jpeg_rows import read_rows
        reader=read_rows
    result=compare(args.game) if args.role=='pair' else read_game(args.game,args.course,args.role,reader)
    args.output.write_text(json.dumps(result,indent=2)+'\n')
