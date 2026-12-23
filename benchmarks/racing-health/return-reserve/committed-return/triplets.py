"""Run both complementary return-price policies and the unchanged release."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from races import capture,game,role_report
from pair import read,stage,check_player

ROLES=('release','returning','other')
ORDERS={'s':ROLES,'t':('returning','other','release'),'f':('other','release','returning'),
        'stock':('release','other','returning'),'w':('returning','release','other'),'x':('other','returning','release')}
SEEDS={'s':410563,'t':107043,'f':223607,'stock':None,'w':559310,'x':872114}
COURSES={n:(seed,30 if n=='stock' else 120,ORDERS[n][0]) for n,seed in SEEDS.items()}


def build_players(root,study=HERE):
    stage(root,notebook_release=read(study.parent/'release.json'))
    (root/'source').rename(root/'release')
    (root/'sdcp-contest.ipynb').rename(root/'release.ipynb')
    ids=read(study/'builds.json')
    check_player(root,'release',ids['release'])
    for role in ('returning','other'):
        dst=root/role
        shutil.copytree(root/'release',dst)
        for patch in (study.parent/'planner.patch',study/(role+'.patch')):
            subprocess.run(['patch','-p1','-i',patch],cwd=dst,check=True)
        subprocess.run([sys.executable,'build_submission.py',root/(role+'.ipynb')],cwd=dst,check=True)
        check_player(root,role,ids[role])


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('root',type=Path);p.add_argument('road',choices=COURSES)
    mode=p.add_mutually_exclusive_group();mode.add_argument('--play',choices=ROLES);mode.add_argument('--audit',choices=ROLES)
    a=p.parse_args();root=a.root.resolve()
    if a.play:
        seed,seconds,_=COURSES[a.road];game(root,a.road,a.play,minutes=seconds/60,seed=seed)
    elif a.audit:role_report(root,a.road,a.audit,audit=True,study=HERE,courses=COURSES)
    else:capture(root,a.road,study=HERE,courses=COURSES,runner=__file__,audit=True,builder=build_players,order=ORDERS[a.road])
