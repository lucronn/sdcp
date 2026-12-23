"""Aggregate the first Linux attempts and independently transcribed result cards."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parent
sys.path.insert(0, str(STUDY.parent/'successive-obstacles'))
from cards import cards

ROADS = ('f','g','e','a','stock','k','l')


def read(path):
    return json.loads(path.read_bytes())


def results(root, labels):
    archives = read(STUDY/'archives.json')
    audit = read(STUDY/'e-audit.json')
    roads = {}
    used_labels = set()
    for road in ROADS:
        folder = root/road
        if (folder/'host.json').is_file():
            host = read(folder/'host.json')
            assert host['os'] == 'Linux' and host['machine'] == 'x86_64'
        else:
            assert road=='e' and archives[road]['runner']=='ubuntu-24.04' and archives[road]['job_result']=='failure'
        builds = read(STUDY/'builds.json')
        roads[road] = pair = {}
        for role in ('release','trial'):
            race = folder/(road+'-'+role)
            row = audit[role].copy() if road=='e' else read(folder/(role+'-result.json'))
            row.setdefault('complete',True)
            count = row['turns']
            assert row['book']==builds[role]['notebook'] and row['road']==road and row['role']==role
            expected = round(row['seconds']*5)-1
            assert count==row['matched'] and row['camera_frames']==expected*4
            if row['complete']:
                assert count==expected
            else:
                assert (road,role)==('e','release') and expected-count==row['decision_grid']['unobserved_points']==1
            assert row['drawn']==round(row['seconds']*20)
            assert row['crashes']==len(row['printed_scores'])==len(row['life_hud_peaks'])
            raw_cards = cards(race)
            assert len(raw_cards)==row['crashes']
            points = []
            for (card,_),start,automatic in zip(raw_cards,row['crash_frames'],row['printed_scores'],strict=True):
                assert 0<=card['frame']-start<4
                key = card['score_crop']
                value = labels[key]
                assert type(value) is int and value>=0
                if automatic is not None:
                    assert automatic==value
                used_labels.add(key)
                points.append(value)
            receipt = read(race/'practice.json')
            photo = receipt['racing_peak_picture']
            assert sha256((race/photo['image']).read_bytes()).hexdigest()==photo['sha256']
            assert photo['score']==row['hud_best']==receipt['racing']['best_visible']
            row['best'] = max([row['hud_best'],*points])
            row['read_cards'] = points
            pair[role] = row
        assert pair['release']['layout']==pair['trial']['layout']
    assert used_labels==set(labels)
    def delta(road, key):
        return roads[road]['trial'][key]-roads[road]['release'][key]
    gates = dict(complete=all(row['complete'] for pair in roads.values() for row in pair.values()),
        f_crashes=delta('f','crashes')<0, f_score=delta('f','best')>0,
        previous_courses=all(delta(r,'best')>=0 and delta(r,'crashes')<=0 for r in ('g','e','a','stock')),
        fresh_crashes=all(delta(r,'crashes')<=0 for r in ('k','l')),
        fresh_total=sum(delta(r,'best') for r in ('k','l'))>=0)
    return dict(roads=roads, decisions=sum(row['turns'] for pair in roads.values() for row in pair.values()),
                gates=gates, qualifies_for_stock=all(gates.values()))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--check',action='store_true')
    args=parser.parse_args()
    output=results(args.root,read(STUDY/'card-labels.json'))
    if args.check:
        assert read(STUDY/'results.json')==output
    else:
        (STUDY/'results.json').write_text(json.dumps(output,indent=2)+'\n')
    print(output['gates'])
