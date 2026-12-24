"""Run the registered notebook order through the original organizer, keeping every attempt."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
ORDER = (('transfer','parent'),('transfer','trial'),('transfer','trial'),('transfer','parent'),
         ('development','parent'),('development','trial'),('transfer','trial'),('transfer','parent'))


def play(parent,trial,kits,out,start=1):
    out.mkdir(exist_ok=start>1)
    for i,(course,role) in enumerate(ORDER,1):
        package = parent if role == 'parent' else trial
        dest = out / f'{i:02}-{course}-{role}'
        if i<start:
            if json.loads(dest.with_suffix('.status.json').read_bytes())['exit_code']!=0:
                raise ValueError(f'Incomplete earlier game: {dest.name}')
            continue
        kit,day,salt = (('offline-organizer','2027-03-02','columns-mar02') if course=='transfer' else
                        ('development-organizer','2026-12-24','columns-dec24'))
        cmd = [sys.executable,BENCH/'unfamiliar-paddle/play.py',package/'installed',kits/kit,
               package/'sdcp-contest.ipynb',dest,'columns','--minutes','.5','--day',day,
               '--seed-salt',salt,'--profile-decisions']
        with dest.with_suffix('.log').open('x') as log:
            result=subprocess.run(cmd,stdout=log,stderr=subprocess.STDOUT)
        dest.with_suffix('.status.json').write_text(json.dumps({'exit_code':result.returncode})+'\n')
        print(dest.name,result.returncode,flush=True)


if __name__=='__main__':
    p=ArgumentParser(description=__doc__)
    for name in ('parent','trial','kits','out'):
        p.add_argument(name,type=Path)
    p.add_argument('--start',type=int,choices=range(1,len(ORDER)+1),default=1)
    a=p.parse_args()
    play(a.parent,a.trial,a.kits,a.out,a.start)
