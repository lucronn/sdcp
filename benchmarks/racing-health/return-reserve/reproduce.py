"""Download the frozen players and original races and recompute each published comparison."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import subprocess
import sys

from races import COURSES, HERE, build
from single import selected
sys.path.insert(0,str(HERE.parent/'last-clear-turn'))
from verify import restore,run
from pair import read


def historical(root,players,existing):
    prior=existing
    if prior is None:
        prior=root/'earlier';prior.mkdir()
        source=read(HERE.parent/'last-clear-turn/archives.json')
        names=('s','t','stock','e','f','o','p','u','v')
        with ThreadPoolExecutor(max_workers=2) as pool:
            list(pool.map(lambda name:restore(prior,name,source[name]),names))
    run(HERE/'archive.py',prior,players,'--check')
    run(HERE/'routes.py',prior/'s/s-release',players,'--check')


def fresh(root,players):
    (root/'linux').mkdir();(root/'moves').mkdir()
    manifest=read(HERE/'archives.json')
    def get(case):
        directory=root/'linux' if case in COURSES else (root if case=='mac-s' else root/'moves')
        restore(directory,case,manifest[case])
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(get,(*COURSES,'mac-s',*selected())))
    run(HERE/'assess.py',root,players,'--check')
    run(HERE/'pickup.py',root/'linux/s/s-release',root/'moves/departure/s-player',players,'--check')


def crossed_t(root,players):
    folder=root/'t-switches';folder.mkdir()
    manifest=read(HERE/'t-archives.json')
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(lambda case:restore(folder,case,manifest[case]),('first-only','after-first')))
    run(HERE/'routes.py',root/'linux/t/t-release',players,'--road-t','--check')
    run(HERE/'t_assess.py',root,players,'--check')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path);p.add_argument('--previous',type=Path)
    a=p.parse_args()
    root=a.root.resolve();root.mkdir()
    players=root/'players'
    build(players,HERE)
    run('-c','import sys,unittest;sys.path[:0]=sys.argv[1:4];'
        's=unittest.defaultTestLoader.discover(sys.argv[3],"test_return_budget.py");'
        'assert s.countTestCases()==3;sys.exit(not unittest.TextTestRunner().run(s).wasSuccessful())',
        players/'trial',players/'kit',HERE)
    historical(root,players,a.previous.resolve() if a.previous else None)
    fresh(root,players)
    crossed_t(root,players)
