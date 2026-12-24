"""Verify the three other games and the two Kaggle save layouts."""
import argparse
import os
from pathlib import Path
import subprocess
import sys
from courses import HEALTH,HERE,build
from pair import read
from pair import save
from wider import stock
from stock_outcome import compare

GAMES=('blarglike','cavebots','asteroid_capitalist')


def qualify(root,case,study=HERE):
    players=root/'players'
    build(players,study)
    builds=read(study/'builds.json')
    if case=='saves':
        subprocess.run(['sudo','mkdir','-p','/kaggle'],check=True)
        subprocess.run(['sudo','chown',str(os.getuid()),'/kaggle'],check=True)
        subprocess.run(['sudo','install','-m','0444',players/'trial.ipynb','/entry.ipynb'],check=True)
        subprocess.run([sys.executable,HEALTH.parent/'four-color-memory/sequences/save_layouts.py',
                        players,root/'saves','--notebook-sha256',builds['trial']['notebook']],check=True)
        return
    roles=('trial','release') if case=='cavebots' else ('release','trial')
    for role in roles:
        subprocess.run([sys.executable,__file__,players,case,'--play',role],check=True)
    result=compare(players,players,case,builds=builds)
    save(root/'comparison.json',result)
    assert result['passed']


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('case',choices=(*GAMES,'saves'))
    p.add_argument('--play',choices=('release','trial'))
    p.add_argument('--study', choices=(HERE.name, 'after-result-card', 'confirm-the-crash','cap-stripe-time', 'before-the-descent', 'paired-refill-route', 'score-strip-shortcut'), default=HERE.name)
    a=p.parse_args()
    if a.play:
        stock(a.root.resolve(),a.case,a.play)
    else:
        qualify(a.root.resolve(),a.case,HEALTH / a.study)
