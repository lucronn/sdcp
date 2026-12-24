"""Read the registered comparisons from native pictures and organizer input receipts."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
from play import COURSES, CANDIDATE, PARENT
sys.path.insert(0, str(HERE.parent/'decision-clock/fresh-courses'))
from audit import score_camera
from measure import records, shared


def score_course(course, directory, reader, *, courses=COURSES, notebooks=(PARENT,CANDIDATE)):
    result = {}
    cameras = {}
    actions = {}
    for role, book in zip(('release','trial'), notebooks, strict=True):
        game = directory/'cameras'/role
        result[role] = score_camera(game, courses[course], book, 1.5, reader)
        cameras[role], actions[role], _ = records(game)
        result[role]['missing_decision_frames'] = sorted(set(range(4,1800,4)) - actions[role].keys())
        result[role]['missing_picture_frames'] = sorted(set(range(1,1797)) - cameras[role].keys())
    assert result['release']['seed'] == result['trial']['seed']
    inputs = shared(actions['release'], actions['trial'])
    pictures = shared(cameras['release'], cameras['trial'])
    first = inputs['first_changed']
    until = first or 1796
    moves_match = all(f in actions['release'] and actions['release'][f] == actions['trial'].get(f)
                      for f in range(4, until if first else until + 1, 4))
    prefix = sum(f in cameras['release'] and cameras['release'][f] == cameras['trial'].get(f)
                 for f in range(1, until+1))
    controls = {role: act[first] for role,act in actions.items()} if first else {}
    complete = all(result[role]['status'] == 'ok' and result[role]['game_seconds'] == 90
                   and result[role]['wall_limit_reached'] is None
                   and set(actions[role]) == set(range(4,1800,4))
                   and set(cameras[role]) == set(range(1,1797))
                   and result[role]['acknowledged'] == 448
                   and not any(result[role][key] for key in ('refused','dropped','agent_errors','action_errors','input_timeouts'))
                   for role in actions)
    result['comparison'] = dict(inputs=inputs, pictures=pictures, moves_at_first_difference=controls,
                                through_frame=until, matching_prefix_pictures=prefix,
                                all_earlier_moves_match=moves_match, complete=complete,
                                matched=prefix==until and moves_match)
    return result


def score_panel(root, reader=None):
    courses = {name:score_course(name,root/name,reader) for name in COURSES}
    distinct = len({case['release']['first_jpeg'] for case in courses.values()}) == len(courses)
    fresh = [case for name,case in courses.items() if name!='march']
    gains = [len(case['trial']['occupied_bays'])-len(case['release']['occupied_bays']) for case in fresh]
    return dict(courses=courses, distinct_openings=distinct, fresh_bay_differences=gains,
                transfer_pass=distinct and all(case['comparison']['complete'] and case['comparison']['matched']
                                               for case in fresh) and min(gains)>=0 and max(gains)>0)


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--native-source',type=Path)
    args=cli.parse_args()
    reader=None
    if args.native_source:
        sys.path.insert(0,str(args.native_source.resolve()))
        from jpeg_rows import read_rows
        reader=read_rows
    args.output.write_text(json.dumps(score_panel(args.root,reader),indent=2)+'\n')
