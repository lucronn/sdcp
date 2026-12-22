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
from stage import CASES, stage

PARENT = 'pictured-three-in-a-row'
SOURCE = '6cf10cc36e5a1651a9886bbe1fc06ec544fba4cc9e3143031e3672bcb61e8978'
def build(root, study, config):
    tag = DOWNLOAD + PARENT + '/'
    prepare(root, source_url=tag+'practice-source.tar.gz',source_sha=SOURCE,
            book_url=tag+'sdcp-contest.ipynb',study_dir=study,patch_file='continue.patch',
            test_file='test_continued_rounds.py',test_name='test_continued_rounds.py',test_counts=(config['release_tests'],config['trial_tests']))


def play(root, case, settings, *, single_round=False):
    dest=root/(case+'-kit')
    stage(root/'kit',root/'upstream.tar.gz',dest,settings['layout'])
    if not single_round:
        catalog=dest/'games.json'
        info=json.loads(catalog.read_bytes())
        info['default_viewport'] = settings['viewport']
        info['games']['board']['description'] += ' Play as many rounds as possible. Win rounds and avoid losses.'
        info['games']['board']['controls'] += ' After each result, click Next Round to keep playing.'
        catalog.write_text(json.dumps(info,indent=2)+'\n')
    day,salt,roles=settings['day'],settings['salt'],settings['order']
    for role in roles:
        name=case+'-'+role
        with (root/(name+'.log')).open('x') as out:
            subprocess.run([sys.executable,BENCH/'unfamiliar-paddle/play.py',root/role,dest,root/(role+'.ipynb'),
                            root/name,'board','--day',day,'--seed-salt',salt,'--minutes',str(1/3) if single_round else '1'],
                           cwd=root/role,stdout=out,stderr=subprocess.STDOUT,check=True)


if __name__=='__main__':
    cli=ArgumentParser(description=__doc__)
    cli.add_argument('root',type=Path)
    cli.add_argument('operation',help='build, play-all, or a registered case name')
    cli.add_argument('--study',type=Path,default=HERE)
    args=cli.parse_args()
    study=args.study.resolve()
    config=json.loads((study/'cases.json').read_bytes())
    root=args.root.resolve()
    if args.operation=='build':
        build(root,study,config)
    elif args.operation=='play-once':
        for layout,(width,height,day,salt) in CASES.items():
            order=('release','trial') if layout=='wide' else ('trial','release')
            settings=dict(layout=layout,viewport=[width,height],day=day,salt=salt,order=order)
            play(root,layout,settings,single_round=True)
    elif args.operation=='play-all':
        for case,settings in config['cases'].items():
            play(root,case,settings)
    else:
        play(root,args.operation,config['cases'][args.operation])
