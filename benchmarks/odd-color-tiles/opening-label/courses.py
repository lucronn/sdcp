"""Play the two previously unopened square courses and keep the first run of each notebook."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
PARENT=HERE.parent
CASES={"landscape":((712,694),"2033-07-03","shade-start-landscape-v1"),
       "portrait":((516,804),"2033-07-07","shade-start-portrait-v1")}


def play(project,sdk,old,new,root,cases=tuple(CASES)):
    pins=[json.loads((p/"package.json").read_bytes())["notebook"] for p in (PARENT,HERE)]
    assert [sha256(p.read_bytes()).hexdigest() for p in (old,new)]==pins
    root.mkdir(exist_ok=True,parents=True)
    stage=run_path(str(PARENT/"stage.py"))["stage"]
    for case in cases:
        size,day,salt=CASES[case]
        kit=root/("kit-"+case)
        stage(sdk,root/"faint.tgz",kit,"wide")
        manifest=kit/"games.json"
        config=json.loads(manifest.read_bytes())
        config["default_viewport"]=list(size)
        manifest.write_text(json.dumps(config,indent=2)+"\n")
        for role,book in (("first",old),("revised",new)):
            name=role+"-"+case
            with (root/(name+".log")).open("x") as log:
                subprocess.run([sys.executable,"-B",PARENT.parent/"unfamiliar-paddle/play.py",project,kit,book,
                                root/name,"board","--day",day,"--seed-salt",salt,"--minutes",".5"],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
            print(name,"finished",flush=True)


if __name__=="__main__":
    play(*(Path(p).resolve() for p in sys.argv[1:]))
