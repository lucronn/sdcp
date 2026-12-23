"""Run the lateral clearance reader against the selected contest notebook."""
import argparse
import os
from pathlib import Path
import sys

SCRIPTS = Path(__file__).resolve().parent
HEALTH = SCRIPTS.parent
HERE = HEALTH / os.environ.get('SDCP_CLEARANCE_STUDY', SCRIPTS.name)
sys.path.insert(0,str(HEALTH/'last-clear-turn'))
from study import build
from pair import capture, game, read, role_report

SEEDS = dict(z3=473280,s=410563,t=107043,e=173205,a=314159,new1=541409,
             f=223607,stock=None,w=559310,x=872114,o=467903,p=479583,q=517157,r=263350,
             u=446531,v=827579,y=988627,z1=912898,z2=614149,new2=841232,new3=600198,new4=252506)

FRESH = (621853, 907657, 347982, 680443, 966190, 801991, 236778, 939749)
SEEDS.update({f'holdout{i}':seed for i,seed in enumerate(FRESH,1)})
LAST_EIGHT = {f'fresh{i}':seed for i,seed in enumerate((471357, 147400, 476381, 337069, 518136, 179636, 127879, 521789),1)}
SEEDS.update(LAST_EIGHT)


PREVIOUS_EIGHT = dict(zip(('open1','open2','open3','open4','open5','open6','open7','open8'),(486597, 703201, 409469, 442089, 482755, 669952, 508495, 626049),strict=True))
SEEDS.update(PREVIOUS_EIGHT)
PRIMARY = ('open6','holdout4','fresh5','o')
REMAINING = tuple(n for n in SEEDS if n not in PRIMARY)
from random import Random
UNOPENED = {'extra'+str(i):seed for i,seed in enumerate(Random(669952).sample(range(100000,1000000),8),1)}
assert set(UNOPENED.values()).isdisjoint(SEEDS.values())
SEEDS.update(UNOPENED)
if (HERE / 'courses.json').is_file():
    registered = read(HERE / 'courses.json')
    earlier = HERE / 'prior-study.json'
    if earlier.is_file():
        history = read(earlier)
        for study_name in (history['study'], *history.get('additional_studies', [])):
            previous = read(HEALTH / study_name / 'courses.json')
            for courses in previous.values():
                for name, seed in courses.items():
                    assert name not in SEEDS or SEEDS[name] == seed
                    SEEDS[name] = seed
        for seed_file in history.get('seed_files', []):
            for name, seed in read(HEALTH / seed_file).items():
                assert name not in SEEDS or SEEDS[name] == seed
                SEEDS[name] = seed
    known = registered['primary']
    fresh = registered['unseen']
    assert set(known) <= set(SEEDS) and all(SEEDS[n] == s for n, s in known.items())
    assert set(fresh).isdisjoint(SEEDS) and set(fresh.values()).isdisjoint(SEEDS.values())
    assert len(set(fresh.values())) == len(fresh)
    PRIMARY, UNOPENED = tuple(known), fresh
    REMAINING = tuple(n for n in SEEDS if n not in known)
    SEEDS = {**known, **fresh, **{n: SEEDS[n] for n in REMAINING}}
COURSES = {name:(seed,30 if name in ('a','stock') else 120,'trial' if i%2==0 else 'release')
           for i,(name,seed) in enumerate(SEEDS.items())}


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('root',type=Path)
    p.add_argument('road',choices=COURSES)
    mode=p.add_mutually_exclusive_group()
    mode.add_argument('--play',choices=('release','trial'))
    mode.add_argument('--audit',choices=('release','trial'))
    a=p.parse_args()
    root=a.root.resolve()
    if a.play:
        seed,seconds,_=COURSES[a.road]
        game(root,a.road,a.play,minutes=seconds/60,seed=seed)
    elif a.audit:
        role_report(root,a.road,a.audit,audit=True,study=HERE,courses=COURSES)
    else:
        capture(root,a.road,study=HERE,courses=COURSES,runner=__file__,audit=True,builder=build)
