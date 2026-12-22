"""Run one registered pair with the two frozen planners on a fresh organizer worker."""
import argparse
from pathlib import Path
import sys

STUDY = Path(__file__).resolve().parent
sys.path.insert(1,str(STUDY.parent/'successive-obstacles'))
from pair import OTHERS, PARENT, SOURCE, game, pair, prepare, read, stock

COURSES = {'e':(173205,2,'trial'), 'a':(314159,.5,'release'), 'h':(264575,2,'release'),
           'j':(282843,.75,'trial'), 'stock':(None,.5,'trial')}


def build(root):
    return prepare(root,source_url=PARENT+'practice-source.tar.gz',source_sha=SOURCE,
                   book_url=PARENT+'sdcp-contest.ipynb',study_dir=STUDY,patch_file='contact.patch',
                   test_file='test_contact_path.py',test_name='test_contact_path.py',test_counts=(554,558))


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('root',type=Path)
    parser.add_argument('name',choices=[*COURSES,*OTHERS])
    parser.add_argument('--role',choices=('release','trial'))
    args=parser.parse_args()
    root=args.root.resolve()
    if args.role is None:
        pair(root,args.name,build_sources=build,courses=COURSES,runner=__file__,study=STUDY)
    elif args.name in COURSES:
        seed,minutes,_=COURSES[args.name]
        game(root,args.name,args.role,minutes=minutes,seed=seed)
    else:
        stock(root,args.name,args.role)
