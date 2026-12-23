"""Read visible scorecards and verify the clocks and provenance of both race entrants."""
from hashlib import sha256
from pathlib import Path
import sys
from pair import read

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'successive-obstacles'))
from cards import cards


def audited_roads(root, labels, study, courses, roles=('release','trial'), host_files=None):
    roads={}
    used=set()
    builds=read(study/'builds.json')
    for road,(seed,seconds,first) in courses.items():
        folder=root/road
        host=read(folder/(host_files or {}).get(road, 'host.json'))
        assert host['os']=='Linux' and host['machine']=='x86_64' and host['order'][0]==first
        assert host['stage']['verified_files']==102 and host['stage']['notebook']==builds['release']['notebook']
        pair=roads[road]={}
        assert sorted(host['order']) == sorted(roles)
        for role in roles:
            row=read(folder/(role+'-audit.json'))
            path=folder/(road+'-'+role)
            receipt=read(path/'practice.json')
            assert row['seconds']==seconds==receipt['game_s'] and row['book']==builds[role]['notebook']
            assert (receipt.get('practice_racing_layout') or {}).get('seed')==seed
            assert row['turns']==row['matched']==row['decision_grid']['observed_points']
            assert row['drawn']==seconds*20 and row['raw'] is None and row['saved']==0
            wanted=seconds*5-1
            missing=row['decision_grid']['unobserved_points']
            assert wanted-row['turns']==missing
            if row['complete']:
                assert row['camera_frames']==wanted*4 and missing==0
            peak=receipt['racing_peak_picture']
            assert sha256((path/peak['image']).read_bytes()).hexdigest()==peak['sha256']
            assert peak['score']==row['hud_best']==receipt['racing']['best_visible']
            pictured=[]
            for (card,_),onset,automatic in zip(cards(path),row['crash_frames'],row['printed_scores'],strict=True):
                assert 0<=card['frame']-onset<4
                crop=card['score_crop']
                value=labels[crop]
                assert type(value) is int and value>=0 and (automatic is None or value==automatic)
                used.add(crop)
                pictured.append(value)
            assert len(pictured)==row['crashes']
            pair[role]=dict(seconds=seconds,best=max([row['hud_best'],*pictured]),crashes=row['crashes'],cards=pictured,
                final=row['final'],crash_frames=row['crash_frames'],complete=row['complete'],controls=row['matched'],
                camera_frames=row['camera_frames'],missing=missing,layout=row['layout'])
        assert len({row['layout'] for row in pair.values()})==1
    assert used==set(labels)
    return roads
