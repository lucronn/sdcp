"""Build the frozen pair and play the registered one-minute rounds on stock Linux."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH/'racing-health/steering-timeline'))
from run import DOWNLOAD, prepare
sys.path.insert(0,str(HERE.parent))
from stage import stage

PARENT = 'pictured-three-in-a-row'
SOURCE = '6cf10cc36e5a1651a9886bbe1fc06ec544fba4cc9e3143031e3672bcb61e8978'
CASES = {'wide':('2027-01-13','consecutive-lines-wide',('release','trial')),
         'narrow':('2027-02-26','consecutive-lines-narrow',('trial','release'))}


def build(root):
    tag = DOWNLOAD + PARENT + '/'
    prepare(root, source_url=tag+'practice-source.tar.gz',source_sha=SOURCE,
            book_url=tag+'sdcp-contest.ipynb',study_dir=HERE,patch_file='continue.patch',
            test_file='test_continued_rounds.py',test_name='test_continued_rounds.py',test_counts=(583,587))


def play(root, case):
    dest=root/(case+'-kit')
    stage(root/'kit',root/'upstream.tar.gz',dest,case)
    catalog=dest/'games.json'
    info=json.loads(catalog.read_bytes())
    info['games']['board']['description'] += ' Play as many rounds as possible. Win rounds and avoid losses.'
    info['games']['board']['controls'] += ' After each result, click Next Round to keep playing.'
    catalog.write_text(json.dumps(info,indent=2)+'\n')
    day,salt,roles=CASES[case]
    for role in roles:
        name=case+'-'+role
        with (root/(name+'.log')).open('x') as out:
            subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',root/role,dest,root/(role+'.ipynb'),
                            root/name,'board','--day',day,'--seed-salt',salt,'--minutes','1'],
                           cwd=root/role,stdout=out,stderr=subprocess.STDOUT,check=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('operation',choices=('build',*CASES))
    args=cli.parse_args()
    if args.operation=='build':
        build(args.root.resolve())
    else:
        play(args.root.resolve(),args.operation)
