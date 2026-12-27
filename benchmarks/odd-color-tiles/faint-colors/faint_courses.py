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
WIN_COURSES={
    "oblong":((896,660),"2033-08-03","color-finish-oblong-v1"),
    "compact":((816,636),"2033-08-05","color-finish-compact-v1"),
}


def play(source, sdk, selected, revised, root, cases=tuple(CASES), settings=CASES):
    for folder, book in ((BASE,selected),(HERE,revised)):
        assert sha256(book.read_bytes()).hexdigest()==json.loads((folder/"package.json").read_bytes())["notebook"]
    root.mkdir(exist_ok=True,parents=True)
    stage=run_path(str(COLOR/"stage.py"))["stage"]
    for case in cases:
        size,day,salt=settings[case]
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
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__)
    for name in ("source","sdk","selected","revised","root"):
        cli.add_argument(name,type=Path)
    cli.add_argument("--win-courses",action="store_true")
    args=cli.parse_args()
    chosen=WIN_COURSES if args.win_courses else CASES
    play(args.source,args.sdk,args.selected,args.revised,args.root,chosen,chosen)
