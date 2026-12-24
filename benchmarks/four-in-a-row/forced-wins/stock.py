"""Run two complete, independent public game circuits and compare the original receipts."""
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path[:0] = [str(BENCH/'crate-pushing/goal-check'),str(BENCH/'submission-output/public-roster/hosted-linux'),
                str(HERE.parent),str(BENCH/'four-color-memory/sequences')]
from roster import read_circuit, compare_circuits, retain_circuit
from prepare import stage
from build import install_helpers
from save_layouts import save_layouts


def read(path):
    return json.loads(path.read_bytes())


def write(path,data):
    path.write_text(json.dumps(data,indent=2)+'\n')


def audit(out, pins):
    runs = {role:read_circuit(out/role,pin['notebook']) for role,pin in pins.items()}
    stock = compare_circuits(runs['release'],runs['trial'])
    checks = {}
    for role,pin in pins.items():
        log = (out/(role+'-tests.log')).read_text()
        assert re.search(r'^Ran '+str(pin['tests'])+r' tests in ',log,re.M)
        assert 'skipped' not in log and log.rstrip().endswith('OK')
        native = read(out/role/'gga_run_details.json')['per_game_results']
        checks[role] = all(r['picture_stats']['drawn']==600 and r['render_stats']['input_timeouts']==0 for r in native)
    saves = {}
    if read(out/'host.json')['system']=='Linux':
        saves=read(out/'saves/saves.json')
        assert set(saves)=={'nested','flat'} and all(
            r['cells']==pins['trial']['cells'] and r['notebook']==pins['trial']['notebook'] and
            r['rows']==[{'game_id':'placeholder','score':0.0}] for r in saves.values())
    return dict(passed=all(checks.values()) and all(r['qualifies'] for r in stock.values()),
                games=stock, native=checks, save_layouts=saves, host=read(out/'host.json'))


def run(root, out, pins, offline=None):
    out.mkdir(parents=True)
    write(out/'host.json',dict(system=platform.system(),cpu=platform.machine(),run=os.getenv('GITHUB_RUN_ID')))
    for role, pin in pins.items():
        source = root/role
        if offline is None:
            stage(source,notebook_release=pin)
            install_helpers(source)
            kit, book, project = source/'kit', source/'sdcp-contest.ipynb', source/'source'
        else:
            kit=Path(offline['kit'])
            book,project=(Path(offline[role][name]) for name in ('book','source'))
        assert sha256(book.read_bytes()).hexdigest()==pin['notebook']
        with (out/(role+'-tests.log')).open('x') as log:
            subprocess.run([sys.executable,'-m','unittest','discover','-s','tests'],cwd=project,
                           env=dict(os.environ,PYTHONPATH=str(kit)),stdout=log,stderr=subprocess.STDOUT,check=True)
        if role=='trial' and platform.system()=='Linux':
            subprocess.run(['sudo','install','-d','-o',str(os.getuid()),'-g',str(os.getgid()),'/kaggle'],check=True)
            subprocess.run(['sudo','install','-m','0444',book,'/entry.ipynb'],check=True)
            save_layouts(source,out/'saves',pin['notebook'],pin['helpers'])
        raw=root/(role+'-stock')
        with (out/(role+'-practice.log')).open('x') as log:
            subprocess.run([sys.executable,'practice_notebook.py',book,raw,'--official',kit,'--games','all',
                            '--minutes','.5','--practice-date','2026-07-23','--reuse-tool-catalog','--hash-frames'],
                           cwd=project,stdout=log,stderr=subprocess.STDOUT,check=True)
        retain_circuit(raw,out/role,pin['notebook'])
    result=audit(out,pins)
    write(out/'comparison.json',result)
    if not result['passed']:
        raise ValueError('The standard game comparison missed a registered condition')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('--root',type=Path)
    cli.add_argument('--local-inputs',type=Path)
    cli.add_argument('--study',type=Path,default=HERE)
    a=cli.parse_args()
    pins=read(a.study/'releases.json')
    if a.root:
        run(a.root.resolve(),a.output.resolve(),pins,read(a.local_inputs) if a.local_inputs else None)
    else:
        result=audit(a.output,pins)
        assert result==read(a.output/'comparison.json') and result['passed']
        print('Verified four games and both players')
