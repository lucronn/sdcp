"""Re-read the six flight cameras and both stock circuits, then apply the published criteria."""
from argparse import ArgumentParser
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import json
from pathlib import Path
import sys

from play import BENCH, CASES, HERE, IDS, SOURCE, TESTS, read
sys.path.insert(0,str(HERE.parent))
from linux_hud import calibrated_reader
from scoreboard import read_score as original_reading
from score_tables import clock_clean, control_receipts, compare_until
from compare import differences
from referee import check
from roster import GAMES, compare_circuits, read_circuit


def host(folder,name,first):
    receipt = read(folder/'host.json')
    assert receipt['os']=='Linux' and receipt['machine']=='x86_64'
    assert receipt['notebooks']==IDS and receipt['source']==SOURCE and receipt['course']==name
    pins = read(BENCH/'submission-output/public-roster/hosted-linux/inputs.json')
    assert receipt['kit']==pins['commit'] and receipt['files']==len(pins['files'])
    a,b = receipt['schedule']
    assert [a['role'],b['role']]==[first,'release' if first=='trial' else 'trial']
    assert a['start']<a['end']<=b['start']<b['end']
    for role,count in zip(('release','trial'),TESTS,strict=True):
        suite = (folder/(role+'-tests.log')).read_text()
        assert f'Ran {count} tests' in suite and suite.rstrip().endswith('OK') and 'skipped' not in suite
    return receipt['run']


def course(folder,name,reader):
    cfg = CASES[name]
    capture = host(folder,name,cfg['first'])
    runs = {role:folder/(name+'-'+role) for role in IDS}
    rows = {}
    for role,path in runs.items():
        game, = read(path/'gga_run_details.json')['per_game_results']
        coverage = dict(original_readable=0,linux_readable=0,both_readable=0,agreed=0)
        def score(jpeg):
            original = original_reading(jpeg)
            current = reader(jpeg)
            coverage['original_readable'] += original is not None
            coverage['linux_readable'] += current is not None
            if original is not None and current is not None:
                coverage['both_readable'] += 1
                coverage['agreed'] += current == original
            return current
        row = check(folder,name,role,IDS[role]['notebook'],folder=path,course=cfg,score_reader=score)
        row['score_coverage'] = coverage
        row['complete'] = row['clean'] and row['drawn']==900 and clock_clean(game)
        row['keys'] = control_receipts(path,cfg['hold'])
        row['first_flight_gates'] = row['attempts_with_crossings'].get(1,0)
        # JSON object keys are strings in the archived scorecard.
        row['attempts_with_crossings'] = {str(attempt): count for attempt,count in row['attempts_with_crossings'].items()}
        row['best'] = row['peak_score']['score'] if row['peak_score'] else None
        rows[role] = row
    old,new = rows.values()
    assert old['seed']==new['seed']
    match = compare_until(runs['release'],runs['trial'],896)
    if name=='prose':
        outcome = (match==dict(controls=224,frames=896) and new['best'] is not None
                   and new['best']==old['best'] and new['best']>0)
    else:
        outcome = (new['keys']['demonstrated'] and new['first_flight_gates']>=3
                   and None not in (old['best'],new['best']) and new['best']>old['best'])
    return dict(capture=capture,**rows,matches=match,first_difference=differences(runs['release'],runs['trial']),
                passed=outcome and all(row['complete'] for row in rows.values()))


def circuit(folder):
    capture = host(folder,'stock','release')
    runs = {}
    for role,v in IDS.items():
        path = folder/('stock-'+role)
        listener = read(path/'notebook/listening.json')
        assert listener['notebook_sha256']==v['notebook']
        items = read_circuit(path,v['notebook'],raw=True)
        for game in read(path/'gga_run_details.json')['per_game_results']:
            name = game['game_id']
            items[name][1]['clean'] &= clock_clean(game) and game['picture_stats']['drawn']==600
        runs[role] = items
    comparisons = compare_circuits(runs['release'],runs['trial'])
    return dict(capture=capture,games=comparisons,passed=all(comparisons[n]['qualifies'] for n in GAMES))


def measure(root):
    reader = calibrated_reader(root/'author/author-trial')
    with ThreadPoolExecutor(max_workers=3) as pool:
        futures = {name:pool.submit(course,root/name,name,reader) for name in CASES}
        stock = circuit(root/'stock')
        courses = {name:future.result() for name,future in futures.items()}
    return dict(courses=courses,stock=stock,qualified=stock['passed'] and all(c['passed'] for c in courses.values()))


if __name__=='__main__':
    cli = ArgumentParser(description=__doc__)
    cli.add_argument('games',type=Path)
    cli.add_argument('output',type=Path)
    args = cli.parse_args()
    result = measure(args.games.resolve())
    args.output.write_text(json.dumps(result,indent=2)+'\n')
    print({n:c['passed'] for n,c in result['courses'].items()},'stock',result['stock']['passed'])
