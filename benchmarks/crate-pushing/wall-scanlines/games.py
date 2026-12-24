"""Run the frozen players on two new layouts using the normal practice gateway."""
from argparse import ArgumentParser
import gzip
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import shutil
import subprocess
import sys
import tarfile

HERE=Path(__file__).resolve().parent
CRATES=HERE.parent
BENCH=CRATES.parent
HOST=BENCH/'submission-output/public-roster/hosted-linux'
CASES={13:([1050,880],('previous','trial')),14:([1190,920],('trial','previous'))}


def read(path):
    return json.loads(path.read_bytes())


def stage(sdk,kit,index,size):
    fixture=read(CRATES/'goal-check/fixture-0.json')
    game=kit/'assets/warehouse'
    game.mkdir(parents=True)
    for module in ('gga','kaggle_evaluation'):
        shutil.copytree(sdk/module,kit/module,ignore=shutil.ignore_patterns('__pycache__'))
    with tarfile.open(CRATES/'goal-check/board-0-source.tar.gz') as tar:
        files=fixture['games']['original']['files']
        assert sorted(tar.getnames())==sorted(files)
        tar.extractall(game,filter='data')
        assert all(sha256((game/k).read_bytes()).hexdigest()==v for k,v in files.items())
    original=gzip.decompress((CRATES/'walking-cost/openings/boxoban-test.txt.gz').read_bytes())
    helper=run_path(str(CRATES/'walking-cost/transfer.py'))
    assert sha256(original).hexdigest()==helper['LEVELS']
    title,*rows=original.decode().split('\n\n')[index].splitlines()
    assert title==f'; {index}' and len(rows)==10 and all(len(row)==10 for row in rows)
    config=game/'constants.js'
    head,old=config.read_text().split('export const levelOneMap = ',1)
    assert old.strip().startswith('[') and old.strip().endswith(']')
    board=',\n'.join('  ['+', '.join(helper['TILES'][v] for v in row)+']' for row in rows)
    config.write_text(head+'export const levelOneMap = [\n'+board+'\n]\n')
    registry=read(sdk/'games.json')
    registry.update(default_viewport=size,games={'warehouse':dict(title='Practice warehouse',genre='Puzzle',
                    published=False, description=fixture['description'], controls=fixture['controls'],
                    viewport=size,entry='warehouse/index.html')})
    (kit/'games.json').write_text(json.dumps(registry,indent=2)+'\n')
    return dict(index=index,viewport=size,map=rows,constants_sha256=sha256(config.read_bytes()).hexdigest())


def run(root,sdk,previous,trial):
    root.mkdir(parents=True)
    records=root/'records'
    records.mkdir()
    pins=read(HERE/'builds.json')
    for index,(size,order) in CASES.items():
        kit=root/f'kit-{index}'
        fixture=stage(sdk,kit,index,size)
        (records/f'fixture-{index}.json').write_text(json.dumps(fixture,indent=2)+'\n')
        first=None
        for role in order:
            package=previous if role=='previous' else trial
            source=package/('installed' if (package/'installed').is_dir() else 'source')
            book=package/'sdcp-contest.ipynb'
            assert sha256(book.read_bytes()).hexdigest()==pins[role]['notebook']
            assert all(sha256((source/k).read_bytes()).hexdigest()==v for k,v in pins[role]['files'].items())
            folder=records/f'board-{index}-{role}'
            cmd=[sys.executable,BENCH/'unfamiliar-paddle/play.py',source,kit,book,folder,'warehouse',
                 '--minutes','.5','--day','2028-06-19','--seed-salt','wall-lines-'+str(index),'--profile-decisions']
            if first:cmd.extend(['--reuse-camera',first/'pictures'])
            with (records/(folder.name+'.log')).open('x') as output:
                subprocess.run(cmd,stdout=output,stderr=subprocess.STDOUT,check=True)
            if first is None:first=folder
            print(folder.name,'finished',flush=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    for name in ('root','sdk','previous','trial'):
        cli.add_argument(name,type=Path)
    args=cli.parse_args()
    run(*(p.resolve() for p in (args.root,args.sdk,args.previous,args.trial)))
