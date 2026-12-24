"""Run the two frozen notebooks on the registered colorful road and verify the original cameras."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import subprocess
import sys

HERE=Path(__file__).resolve().parent
LANES=HERE.parents[2]
BENCH=LANES.parent
sys.path.insert(0,str(LANES))
from stage_transfer import stage
from transfer_score import score
sys.path[:0]=[str(LANES/'transfer'),str(LANES/'transfer/river-edges')]
from bridge_review import review
from occupied import bay_bounds, changes


def confirmed_landings(directory,opening):
    picture=(directory/'pictures'/(opening+'.jpg')).read_bytes()
    assert sha256(picture).hexdigest()==opening
    bays=bay_bounds(picture)
    occupancy=changes(directory)
    arrivals=[]
    for route in review(directory,follow_respawns=True)['crossings']:
        last=route['trajectory'][-1]
        bay,=[i for i,(left,right) in enumerate(bays,1) if left<=last['x']<right]
        confirm=round(route['confirmed']*20)
        witness=next((x for x in occupancy if abs(x['frame']-confirm)<=2 and bay in x['bays']),None)
        if witness:
            arrivals.append(dict(landing=route['landing'],bay=bay,from_frame=route['trajectory'][0]['frame'],
                                 through_frame=last['frame'],occupied=witness,new_frog=route['new_frog']))
    return arrivals


def compare(root):
    results={}
    camera={}
    for role,pin in json.loads((HERE/'builds.json').read_bytes()).items():
        directory=root/'cameras'/role
        results[role]=score(directory,pin['notebook'])
        results[role]['confirmed_landings']=confirmed_landings(directory,results[role]['opening'])
        packets=json.loads((directory/'pictures.json').read_bytes())
        turns=[json.loads(x) for x in (directory/'turns.jsonl').read_bytes().splitlines()]
        camera[role]=[(p['frame'],p['image'],p['recent'],t['tool'],t['params']) for p,t in zip(packets,turns,strict=True)]
    a,b=results['release'],results['trial']
    assert a['seed']==b['seed'] and a['opening']==b['opening']
    checks=dict(full_clock=all(r['drawn']==900 and r['turns']==224 for r in results.values()),
                acknowledged=all(r['acknowledgments']==r['turns']-1 for r in results.values()),
                clean=all(not any(r[k] for k in ('refused','dropped','callback_errors')) for r in results.values()),
                same_camera_and_controls=camera['release']==camera['trial'],
                same_middle_arrivals=a['middle_bank_arrivals']==b['middle_bank_arrivals'],
                same_initial_tracker_arrivals=a['bridge_arrivals']==b['bridge_arrivals'],
                same_crossings=a['confirmed_landings']==b['confirmed_landings'],
                crossings=len(b['confirmed_landings']))
    return dict(players=results,checks=checks,passed=all(checks.values()))


def play(root):
    config=json.loads((HERE/'practice.json').read_bytes())
    pins=json.loads((HERE/'builds.json').read_bytes())
    prepare=runpy.run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))['stage']
    base=root/'staged'
    prepare(base,notebook_release=dict(release=config['parent'],source=config['source'],notebook=config['notebook']))
    source=base/'source'
    subprocess.run(['patch','-p1','-i',HERE/'reader.patch'],cwd=source,check=True)
    trial=root/'trial.ipynb'
    subprocess.run([sys.executable,'build_submission.py',trial],cwd=source,check=True)
    fixture=root/'fixture'
    stage(base/'kit',root/'color-game.tar.gz',fixture)
    for role,book in (('release',base/'sdcp-contest.ipynb'),('trial',trial)):
        assert sha256(book.read_bytes()).hexdigest()==pins[role]['notebook']
        target=root/'cameras'/role
        target.parent.mkdir(exist_ok=True)
        subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',source,fixture,book,target,'crossing',
                        '--minutes','.75','--day','2027-03-11','--seed-salt','lane-history-mar11'],check=True)
    result=compare(root)
    (root/'cameras/pair.json').write_text(json.dumps(result,indent=2)+'\n')
    print(result['checks'])
    return result['passed']

if __name__=='__main__':
    from argparse import ArgumentParser
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('--measure',type=Path,help='Read an existing first-attempt camera pair and save its scorecard.')
    opts=parser.parse_args()
    if opts.measure:
        result=compare(opts.root.resolve())
        opts.measure.write_text(json.dumps(result,indent=2)+'\n')
        print(result['checks'])
        raise SystemExit(0 if result['passed'] else 1)
    raise SystemExit(0 if play(opts.root.resolve()) else 1)
