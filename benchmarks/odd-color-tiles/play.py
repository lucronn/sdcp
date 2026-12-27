"""Play the declared board cases and keep both notebooks' original independent runs."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from stage import CASES,stage

HERE=Path(__file__).resolve().parent


def run(project,sdk,selected,trial,root,cases):
    packages={"selected":HERE.parent/"ring-stacking/confirmed-moves","trial":HERE}
    books={"selected":selected,"trial":trial}
    if any(sha256(books[name].read_bytes()).hexdigest()!=json.loads((p/"package.json").read_bytes())["notebook"] for name,p in packages.items()):
        raise ValueError("Notebook bytes differ from the registered packages")
    root.mkdir(parents=True,exist_ok=True)
    for case in cases:
        game,_,day,salt=CASES[case]
        kit=root/("kit-"+case)
        stage(sdk,root/(game+".tgz"),kit,case)
        for role in ("selected","trial"):
            name=role+"-"+case
            with (root/(name+".log")).open("x") as log:
                subprocess.run([sys.executable,"-B",HERE.parent/"unfamiliar-paddle/play.py",project,kit,books[role],
                                root/name,"board","--day",day,"--seed-salt",salt,"--minutes",".5"],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
            print(name,"finished",flush=True)


if __name__=="__main__":
    run(*(Path(arg).resolve() for arg in sys.argv[1:6]),sys.argv[6:])
