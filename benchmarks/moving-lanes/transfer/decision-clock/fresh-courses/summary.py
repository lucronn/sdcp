"""Apply the public three-course registration to the complete panel."""
import argparse
import json
from itertools import combinations
from pathlib import Path
from audit import records


def summarize(root):
    courses={}
    cameras={}
    for course in ('january','february','march'):
        source=root/course
        def load(name):
            return json.loads((source/(name+'.json')).read_bytes())
        a,b,comparison=(load(item) for item in ('release','trial','comparison'))
        assert a['day']==b['day'] and a['seed']==b['seed']
        hosted=load('hosted')
        pictures, controls, _=records(source/'cameras/release')
        cameras[course]=(pictures,controls)
        courses[course]=dict(release=a,trial=b,comparison=comparison,workflow=hosted['url'],
                             workflow_commit=hosted['headSha'],workflow_conclusion=hosted['conclusion'])
    outcomes=[len(case['trial']['occupied_bays'])-len(case['release']['occupied_bays']) for case in courses.values()]
    fair=all(c['comparison']['all_pictures_through_decision'] and c['comparison']['all_prior_controls']
             for c in courses.values())
    complete=all(c[role]['game_seconds']==600 and c[role]['turns']==2999 and
                 c[role]['status']=='ok' and c[role]['missing_decisions']==0 and
                 c[role]['pictures']==11996 and c[role]['acknowledged']==2998 and
                 not any(c[role][k] for k in ('refused','dropped','agent_errors','action_errors','input_timeouts'))
                 for c in courses.values() for role in ('release','trial'))
    distinct=[]
    for left,right in combinations(cameras,2):
        a,keys_a=cameras[left]
        b,keys_b=cameras[right]
        initial=next((t for t in sorted(a.keys() & b.keys()) if a[t]!=b[t]),None)
        distinct.append(dict(left=left,right=right,first_different_picture=initial,
                             left_jpeg=a.get(initial),right_jpeg=b.get(initial),
                             matching_earlier_inputs=initial is not None and all(
                                 t in keys_a and keys_a[t]==keys_b.get(t) for t in range(4,initial,4))))
    full=all(c[role]['game_seconds']==600 and c[role]['status']=='ok'
             for c in courses.values() for role in ('release','trial'))
    return dict(courses=courses,cross_course_openings=distinct,frogs_gained=outcomes,all_clocks_complete=full,
                all_turns_and_receipts_complete=complete,all_prefixes_verified=fair,
                met_registered_condition=full and fair and max(outcomes)>0 and min(outcomes)>=0)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('games',type=Path)
    p.add_argument('output',type=Path)
    args=p.parse_args()
    args.output.write_text(json.dumps(summarize(args.games),indent=2)+'\n')
