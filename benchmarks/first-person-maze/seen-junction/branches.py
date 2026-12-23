"""Check the openings and the two February excursions against the original camera."""
from argparse import ArgumentParser
from pathlib import Path
import json
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from distant_step import journal
from survey_review import command, photo


def depth_profile(root, digest):
    with photo(root, digest) as image:
        if image.size != (1000, 760):
            raise ValueError("Expected the registered original camera")
        field = np.asarray(image.crop((200, 380, 800, 680)), dtype=np.int16)
    floor = np.all(np.abs(field[1:] - 220) <= 17, axis=2)
    heights = np.where(floor.any(axis=0), 1 + floor.argmax(axis=0), len(field))
    return len(field) / heights, field[0]


def measure(root, earlier):
    _, turns, _, frames = journal(root)
    route = json.loads((root.parent / (root.name + '-route.json')).read_bytes())
    if earlier['trial']['notebook'] != route['notebook'] or route['matching_decisions'] != len(turns):
        raise ValueError("The side-step recording and its native route differ")
    positions = route['positions']
    pitch = route['pictured_initial_opening_width']
    results = []
    for pulse in earlier['side_pulses']:
        start = pulse['start_frame']
        last_turn = next(t for t in reversed(turns) if t['frame'] < start and command(t))
        if command(last_turn)[0] not in ('ArrowLeft', 'ArrowRight'):
            raise ValueError("No previous view reached by a turn at this junction")
        broad, _ = depth_profile(root, last_turn['image_sha256'])
        side, paint = depth_profile(root, frames[start])
        if pulse['key'] == 'd':
            side, paint = side[::-1], paint[::-1]
        left, right = pulse['original_floor']
        # Use an interior quarter of the visible opening. Exclude the mixed occlusion boundary.
        lower = left + (right-left)*6//10
        upper = left + (right-left)*85//100
        face = side[lower:upper]
        depth = float(np.median(face))
        near_flat = np.ptp(face) <= .035 * min(face) and np.max(np.ptp(paint[lower:upper], axis=0)) <= 18
        at_junction = next(r for r in reversed(positions) if r['seconds'] <= start/20)
        departed = next((i for i,r in enumerate(positions) if r['seconds'] > start/20), None)
        returned = next((i for i in range(departed+1,len(positions))
                         if positions[i]['local_position'] == at_junction['local_position']), None) if departed is not None else None
        record = {'seconds':start/20,'side':pulse['key'],'camera':frames[start], 'turn_seconds':last_turn['seconds'],
                  'straight_camera':last_turn['image_sha256'],'pitch':pitch,
                  'original_side_floor':pulse['original_floor'],'interior_columns_from_side':[lower,upper],
                  'flat_end_in_original_columns':bool(near_flat),'end_median_depth_in_passage_widths':depth/pitch,
                  'end_depth_range_in_widths':(float(min(face)/pitch),float(max(face)/pitch)),
                  'prior_central_min_depth_in_widths':float(min(broad[255:346])/pitch),
                  'estimated_junction':at_junction['local_position']}
        if returned is not None:
            record['walked_positions_through_first_return'] = [
                {'seconds':p['seconds'],'estimated_position':p['local_position']} for p in positions[departed:returned+1]]
        results.append(record)
    return {'decisions':len(turns), 'original_archive':earlier['archive'], 'archive_sha256':earlier['sha256'], 'openings':results}


if __name__ == '__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('name',choices=('February','May','September'))
    a=cli.parse_args()
    source = HERE.parent / 'passage-closures'
    earlier = (json.loads((source/'september.json').read_bytes()) if a.name=='September' else
               json.loads((source/'outcomes.json').read_bytes())[a.name])
    print(json.dumps(measure(a.root,earlier),indent=2))
