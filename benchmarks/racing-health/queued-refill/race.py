"""Play the released and revised notebooks on one registered public practice course."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
BENCH=HERE.parents[1]
BASE=BENCH/"odd-color-tiles/faint-colors"
CASES={"standard":(None,30,("trial","selected")),
       "a":(2157846031,45,("selected","trial")),
       "b":(398167203,45,("trial","selected"))}
DAY="2033-09-16"
SALT="queued-racing-pickup-v1"


def play(root,case,role,source,kit,book):
    from_path=BASE if role=="selected" else HERE
    if sha256(book.read_bytes()).hexdigest()!=json.loads((from_path/"package.json").read_bytes())["notebook"]:
        raise ValueError("Wrong notebook for this comparison")
    seed,seconds,_=CASES[case]
    sys.path.insert(0,str(source))
    from practice_racing_course import racing_course
    recorder=run_path(str(BENCH/"unfamiliar-paddle/play.py"))
    with racing_course(kit,"off_line",seed) as (dataset,layout):
        recorder["play"](source,dataset,book,root/(case+"-"+role),"off_line",seconds/60,DAY,SALT,published=True)
        (root/(case+"-"+role)/"layout.json").write_text(json.dumps(layout,indent=2)+"\n")


def pair(root,case,source,kit,selected,trial):
    root.mkdir(parents=True,exist_ok=True)
    for role in CASES[case][2]:
        name=case+"-"+role
        book={"selected":selected,"trial":trial}[role]
        with (root/(name+".log")).open("x") as log:
            subprocess.run([sys.executable,"-B",__file__,"game",root,case,role,source,kit,book],
                           stdout=log,stderr=subprocess.STDOUT,check=True)
        print(name,"finished",flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    subs=p.add_subparsers(dest="mode",required=True)
    for name,files in (("game",("source","kit","book")),("pair",("source","kit","selected","trial"))):
        cli=subs.add_parser(name)
        cli.add_argument("root",type=lambda s:Path(s).resolve())
        cli.add_argument("case",choices=CASES)
        if name=="game":
            cli.add_argument("role",choices=("selected","trial"))
        for key in files:
            cli.add_argument(key,type=lambda s:Path(s).resolve())
    args=vars(p.parse_args())
    mode=args.pop("mode")
    (play if mode=="game" else pair)(**args)
