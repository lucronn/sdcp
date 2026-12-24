"""Replay the originally failing wide-window comparison on an independent Ubuntu host."""
from pathlib import Path
from runpy import run_path
import json
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]


def main(root):
    root.mkdir()
    evidence=root/'evidence'
    evidence.mkdir()
    pins=json.loads((HERE/'pins.json').read_bytes())
    parent=root/'parent'
    stage=run_path(str(BENCH/'submission-output/public-roster/hosted-linux/prepare.py'))['stage']
    stage(parent,notebook_release=dict(release='two-paddle-rally',notebook=pins['previous'],source=pins['parent_source']),
          keep_source_archive=True)
    trial=root/'trial'
    subprocess.run([sys.executable,HERE/'build.py',parent/'practice-source.tar.gz',parent/'kit',trial],check=True)
    assert json.loads((trial/'package.json').read_bytes()) == json.loads((HERE/'package.json').read_bytes())
    games=root/'games'
    games.mkdir()
    run_path(str(HERE.parent/'prepare_courts.py'))['prepare_courts'](parent/'kit',None,games)
    kit=games/'kit-wide'
    import hashlib
    assert hashlib.sha256((kit/'games.json').read_bytes()).hexdigest()==json.loads((HERE.parent/'pins.json').read_bytes())['registries']['wide']
    score=run_path(str(HERE.parent/'audit.py'))['score']
    archive=run_path(str(BENCH/'mixed-practice-roster/evidence.py'))['archive']
    pair={}
    for role,path in [('previous',parent/'sdcp-contest.ipynb'),('trial',trial/'sdcp-contest.ipynb')]:
        prefix='wide-'+role
        with (games/(prefix+'.log')).open('x') as log:
            subprocess.run([sys.executable,HERE.parents[1]/'play.py',trial/'installed',kit,path,games/prefix,'court_b',
                            '--minutes','1','--day','2028-04-20','--seed-salt','two-paddle-rally','--profile-decisions'],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
        pair[role]=score(games/prefix,pins[role])
        archive(games/prefix,evidence/('ubuntu-'+prefix+'.tar.gz'))
    a,b=pair.values()
    assert a['seed']==b['seed'] and a['opening']==b['opening']
    pair['passed']=all(v['complete'] for v in (a,b)) and b['longest']>=4 and b['passes']<a['passes']
    (evidence/'ubuntu-wall.json').write_text(json.dumps(pair,indent=2)+'\n')


if __name__=='__main__':
    main(Path(sys.argv[1]).resolve())
