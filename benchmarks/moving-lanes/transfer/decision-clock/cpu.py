"""Measure the extra decision CPU on the exact same three Mac camera sequences."""
import argparse
import json
from pathlib import Path
import platform
from statistics import median
import subprocess
import sys

HERE = Path(__file__).resolve().parent


def one(source, kit, game):
    sys.path.insert(0,str(HERE.parent/'multiple-frogs'))
    from replay import replay
    times = []
    result = replay(source,kit,game,decision_times=times)
    assert len(times) == result['turns'] == result['matching'] == 449
    return dict(turns=len(times), total_ms=round(sum(times)/1e6,3),
                median_ms=round(median(times)/1e6,3),p95_ms=round(sorted(times)[426]/1e6,3))


def panel(root, kit):
    results = []
    for n in range(4):
        for i,day in enumerate(('july','may','november')):
            roles=('parent','trial') if (n+i)%2==0 else ('trial','parent')
            for role in roles:
                cmd=[sys.executable,str(Path(__file__).resolve()),'one',str(root/(day+'-'+role)/'notebook'),
                     str(kit),str(root/(day+'-parent'))]
                row=json.loads(subprocess.check_output(cmd))
                results.append(dict(day=day,role=role,repeat=n+1,**row))
    totals={role:[round(sum(x['total_ms'] for x in results if x['role']==role and x['repeat']==n),3)
                  for n in range(1,5)] for role in ('parent','trial')}
    return dict(platform=platform.platform(),python=platform.python_version(),clock='participant thread CPU, normal Agent.step',
                turns_per_panel=1347,comparison='Each participant read the release camera in a fresh process; order alternated.',
                total_ms=totals,median_total_ms={role:median(vals) for role,vals in totals.items()},runs=results)


if __name__ == '__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    modes=cli.add_subparsers(dest='mode',required=True)
    sub=modes.add_parser('one')
    for key in ('source','kit','game'):
        sub.add_argument(key,type=Path)
    all_games=modes.add_parser('panel')
    all_games.add_argument('root',type=Path); all_games.add_argument('kit',type=Path)
    args=cli.parse_args()
    result=one(args.source,args.kit,args.game) if args.mode=='one' else panel(args.root,args.kit)
    print(json.dumps(result,indent=2))
