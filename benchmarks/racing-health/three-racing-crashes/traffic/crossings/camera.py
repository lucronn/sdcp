"""Reconstruct the first pictured Z3 and T decisions from the selected entrant."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

from courses import HEALTH, HERE
from pair import read, save
sys.path.insert(0, str(HEALTH/'pictured-car-center'))
from score_ink import recorded_plan


def geometry(source, kit, folders):
    sys.path[:0] = [str(source), str(kit)]
    import agent
    assert sha256((source/'agent.py').read_bytes()).hexdigest() == read(HERE/'builds.json')['release']['agent']
    measured = {}
    for (name, tick), folder in zip((('z3',672),('t',1844)), folders, strict=True):
        turns = [json.loads(line) for line in (folder/'turns.jsonl').read_bytes().splitlines()]
        turn, = [row for row in turns if row['frame'] == tick]
        fact = dict(frame=tick, tool=turn['tool'], params=turn['params'], image=turn['image_sha256'])
        state, picture = recorded_plan(agent, folder, fact)
        x, y, phase = state['queued_contact']
        cadence = state['obs'].info['grid_frames']
        speed = state['scroll_speed']
        center = agent.scoring_stripe_center(state['line'])
        far = y - 8 - round(speed * (cadence + 26))
        near = y + 8 - round(speed * cadence)
        scoring = [px for px in range(8+(x-8)%agent.TRACK_SPEED, 249, agent.TRACK_SPEED) if abs(px-center)<=7]
        squares = agent.road_marks(agent.race_colors(picture).hazards)
        ahead = sorted((box for box in squares if box[0] <= x+8 and box[2] > x-8
                        and box[3] > far and box[1] <= near), key=lambda box: -box[3])
        assert len(ahead)==3 and all(a[1]-b[3]>=16 for a,b in zip(ahead,ahead[1:]))
        measured[name] = dict(frame=tick, picture=fact['image'], committed=[x,y,phase],
                              stripe=center, scoring_columns=scoring, pixels_per_frame=speed,
                              encounters=[dict(box=list(box), open_columns=[px for px in scoring
                                               if px+8 < box[0] or px-8 >= box[2]]) for box in ahead])
    return measured


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    for key in ('source','kit','z3','t'):
        parser.add_argument(key,type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    report=geometry(args.source.resolve(),args.kit.resolve(),(args.z3.resolve(),args.t.resolve()))
    if args.check:
        assert report==read(HERE/'camera.json')
    else:
        save(HERE/'camera.json',report)
