"""Rebuild both notebooks and reproduce the nine-road comparison and the single-turn interventions."""
import argparse
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
import shutil
import subprocess
import sys
from urllib.request import urlopen

from study import build, COURSES, HERE, read
from race_archives import unpack_archive


def restore(folder, name, row):
    filename=row['url'].rsplit('/',1)[-1]
    archive=folder/filename
    with urlopen(row['url'],timeout=120) as response, archive.open('wb') as dst:
        shutil.copyfileobj(response,dst)
    unpack_archive(row,archive,folder/name)


def run(*args):
    subprocess.run([sys.executable,*args],check=True)


def historical(root,players,prior):
    if prior is None:
        prior=root/'earlier-races'
        prior.mkdir()
        for road, row in read(HERE.parent/'refill-value/archives.json').items():
            if road!='mac-f':
                restore(prior,road,row)
    previous=root/'earlier-player'
    previous.mkdir()
    (previous/'trial').symlink_to(players/'release',target_is_directory=True)
    (previous/'kit').symlink_to(players/'kit',target_is_directory=True)
    run(HERE/'reserve.py',prior,previous,'--check')
    run(HERE/'pictured_choice.py',prior,players,'--check')
    run(HERE/'archived_decisions.py',prior,players,'--check')
    return prior


def verify_inputs(root,prior):
    root.mkdir(parents=True,exist_ok=False)
    players=root/'players'
    build(players)
    run('-c', 'import sys,unittest; sys.path[:0]=sys.argv[1:4]; '
        'suite=unittest.defaultTestLoader.discover(sys.argv[3],"test_reachable_refills.py"); '
        'assert suite.countTestCases()==3; sys.exit(not unittest.TextTestRunner().run(suite).wasSuccessful())',
        players/'trial',players/'kit',HERE)
    prior=historical(root,players,prior)
    stage=root/'probe-base'; stage.mkdir()
    for name,target in (('source','release'),('kit','kit')):
        (stage/name).symlink_to(players/target,target_is_directory=True)
    probes=root/'probes';probes.mkdir()
    for batch,row in read(HERE/'probe-archives.json').items():
        restore(probes,batch,row)
    run(HERE/'probe_results.py',probes,prior/'s'/'s-trial',stage,'--check')
    return players


def verify_second(root):
    folder=root/'second'
    folder.mkdir()
    for case,row in read(HERE/'second-archives.json').items():
        restore(folder,case,row)
    run(HERE/'second_choice.py',root/'probes/b/284-idle',root/'players','--check')
    run(HERE/'second_results.py',folder,root/'probes/b/284-idle',root/'probe-base','--check')


def verify_captures(root,players):
    all_rows=read(HERE/'archives.json')
    def replay(batch):
        folder=root/batch
        restore(root,batch,all_rows[batch])
        for role in ('release','trial','kit'):
            (folder/role).symlink_to(players/role,target_is_directory=True)
        if batch == 'v':
            run(HERE/'recover_v.py',folder,'--existing-players',players)
            return
        for role in ('release','trial'):
            receipt=folder/(role+'-audit.json')
            before=read(receipt)
            run(HERE/'study.py',folder,'s' if batch=='mac-s' else batch,'--audit',role)
            assert read(receipt)==before
        print(batch,'verified',flush=True)
    with ThreadPoolExecutor(max_workers=2) as pool:
        list(pool.map(replay,(*COURSES,'mac-s')))
    run(HERE/'results.py',root,players,'--check')
    run(HERE/'results.py',root/'mac-s',players,'--mac','--check')
    run(HERE/'paths.py',root,players,'--check')
    run(HERE/'paths.py',root/'mac-s',players,'--mac','--check')
    run(HERE/'cross_host.py',root/'s',root/'mac-s',players,'--check')


if __name__=='__main__':
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('--previous',type=Path,help='Already verified refill-value racing archives')
    a=cli.parse_args()
    root=a.root.resolve()
    players=verify_inputs(root,a.previous.resolve() if a.previous else None)
    verify_captures(root,players)
    verify_second(root)
