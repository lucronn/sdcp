"""Collect the intact-game, finish, installed-package and independent replay gates."""
from argparse import ArgumentParser
import json
from pathlib import Path
import runpy

HERE = Path(__file__).resolve().parent
shared = runpy.run_path(str(HERE.parent / 'passage-closures/qualify.py'))


def read(path):
    return json.loads(path.read_bytes())


def millis(clock):
    minutes, seconds = clock.split(':')
    whole, fraction = seconds.split('.')
    return (60 * int(minutes) + int(whole))*1000 + int(fraction)


def check_restore(proof, record, role):
    route, score = proof['route'], proof['score']
    game=record[role]
    digest=record['sha256' if role=='trial' else 'control_sha256']
    return (proof['status']=='success' and route['archive_sha256']==score['archive_sha256']==digest
            and route['all_route_fields_equal'] and route['notebook']==game['notebook']
            and score['accepted']==route['matching_decisions']==game['accepted']
            and score['printed_time']==game['card'].get('printed_time')
            and score['verified_finish']==game['card']['verified_finish']
            and score['controls_after_card']==game['controls_after_card'])


def decide(games, stock, package, verification):
    pins=read(HERE/'builds.json')
    new=pins['trial']['notebook']; old=pins['release']['notebook']
    report=stock['report']; failures=[];scores={}
    if (package['notebook']!=new or package['source']!=read(HERE/'package.json')['source']
            or package['installed_tests']!=read(HERE/'practice.json')['test_counts'][1]
            or package['river']['matching']!=2991 or package['river']['turns']!=2991
            or set(package['minefields'])!=set('abcdefl')
            or any(board['turns']!=299 or board['matching']!=299 for board in package['minefields'].values())):
        failures.append('Installed package or earlier games')
    if (not report['passed'] or set(report['save_layouts'])!={'flat','nested'}
            or any(s['notebook']!=new for s in report['save_layouts'].values())
            or len(report['stock'])!=4 or not all(s['qualifies'] for s in report['stock'].values())):
        failures.append('Stock scores, screens, controls or both submission layouts')
    expected={'February','May','September','December','April','July','January'}
    if set(games)!=expected or set(verification)!=expected|{'January previous'}:
        raise ValueError('Missing a registered game or independent replay')
    for name,row in games.items():
        before,after=row['baseline'],row['trial']
        if (not row['same_opening'] or not row['same_seed'] or before['notebook']!=old or after['notebook']!=new
                or not shared['complete'](before) or not shared['complete'](after)):
            failures.append(name+' original camera, notebook, cadence or input')
        if not check_restore(verification[name],row,'trial'):
            failures.append(name+' independent route or finish')
        a,b=shared['outcome'](before),shared['outcome'](after)
        if (name!='January' or a is not None) and b is None:
            failures.append(name+' finish')
        scores[name]={'previous':a,'trial':b,'change_ms':millis(b)-millis(a) if a and b else None,
                      'accepted':after['accepted'],'controls_after_card':after['controls_after_card'],
                      'identical_controls':row['comparison']['controls']['matching'],
                      'identical_pictures':row['comparison']['pictures']['matching'],'run':row['run']}
    if scores['February']['change_ms'] is None or scores['February']['change_ms']>=0:
        failures.append('Earlier February finish')
    if not check_restore(verification['January previous'],games['January'],'baseline'):
        failures.append('January original independent replay')
    return {'selected':old if failures else new,'tested':new,'previous':old,'source':package['source'],
            'passed':not failures,'holds':failures,'games':scores,'installed_tests':package['installed_tests'],
            'checks':{k:v['run'] for k,v in verification.items()}, 'stock':stock['run'],
            'stock_actions':sum(s['matching_controls'] for s in report['stock'].values()),
            'stock_pictures':sum(s['matching_pictures'] for s in report['stock'].values()),
            'prior_river_controls':package['river']['matching'],
            'prior_minefield_controls':sum(v['matching'] for v in package['minefields'].values())}


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('stock_archive',type=Path)
    cli.add_argument('--stock-run',required=True)
    cli.add_argument('--select',action='store_true')
    args=cli.parse_args()
    result={**shared['stock_check'](args.stock_archive,HERE),'run':args.stock_run}
    if args.select:
        result=decide(read(HERE/'games.json'),result,read(HERE/'source-checks.json'),read(HERE/'verification.json'))
    print(json.dumps(result,indent=2))
