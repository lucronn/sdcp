"""Run both notebooks on the two preregistered Color Hunter courses."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
COLOR=HERE.parent
BASE=COLOR/"opening-label"
CASES={
    "wide":((960,600),"2033-07-21","faint-hunter-wide-v1"),
    "square":((748,688),"2033-07-23","faint-hunter-square-v1"),
}


def play(source, sdk, selected, revised, root, cases=tuple(CASES)):
    for folder, book in ((BASE,selected),(HERE,revised)):
        assert sha256(book.read_bytes()).hexdigest()==json.loads((folder/"package.json").read_bytes())["notebook"]
    root.mkdir(exist_ok=True,parents=True)
    stage=run_path(str(COLOR/"stage.py"))["stage"]
    for case in cases:
        size,day,salt=CASES[case]
        kit=root/("kit-"+case)
        stage(sdk,root/"circles.tgz",kit,"circles")
        manifest=kit/"games.json"
        config=json.loads(manifest.read_bytes())
        config["default_viewport"]=list(size)
        manifest.write_text(json.dumps(config,indent=2)+"\n")
        for role,book in (("selected",selected),("revised",revised)):
            name=role+"-"+case
            with (root/(name+".log")).open("x") as log:
                subprocess.run([sys.executable,"-B",COLOR.parent/"unfamiliar-paddle/play.py",source,kit,book,root/name,
                                "board","--day",day,"--seed-salt",salt,"--minutes",".5"],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
            print(name,"finished",flush=True)


if __name__=="__main__":
    play(*(Path(a).resolve() for a in sys.argv[1:]))
