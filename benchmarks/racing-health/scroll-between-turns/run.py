"""Race the two frozen scroll estimators using original public game processes."""
from argparse import ArgumentParser
from pathlib import Path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"finish-line"))
from race import ROLES,archive,play,read,save,score,stage


def prepare(root,local=None):
    stage(root,local,study=HERE,test_pattern="test_race_scroll_transition.py")


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("root",type=lambda name:Path(name).resolve())
    cli.add_argument("case",choices=read(HERE/"courses.json"))
    cli.add_argument("--role",choices=ROLES)
    cli.add_argument("--local",nargs=3,type=lambda name:Path(name).resolve())
    operation=cli.add_mutually_exclusive_group()
    operation.add_argument("--play",choices=ROLES)
    operation.add_argument("--score",choices=ROLES)
    a=cli.parse_args()
    if a.play:
        play(a.root,a.case,a.play,study=HERE)
    elif a.score:
        result=score(a.root,a.case,a.score,study=HERE)
        save(a.root/"evidence"/(a.score+".json"),result)
        print(a.case,a.score,{k:result[k] for k in ("turns","pictures","complete","best","final","raw","saved")})
    else:
        prepare(a.root,a.local)
        evidence=a.root/"evidence"
        evidence.mkdir()
        first=read(HERE/"courses.json")[a.case][2]
        roles=[a.role] if a.role else [first,next(r for r in ROLES if r!=first)]
        for role in roles:
            subprocess.run([sys.executable,__file__,a.root,a.case,"--play",role],check=True)
        archive(a.root,a.case,roles,evidence)
        for role in roles:
            subprocess.run([sys.executable,__file__,a.root,a.case,"--score",role],check=True)
