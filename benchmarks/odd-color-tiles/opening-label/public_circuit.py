"""Compare the frozen revision with the selected ring release on the four public games."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE=Path(__file__).resolve().parent
DATE="2033-07-13"
SALT="shade-opening-starters-v1"
OPTIONS=dict(trial=HERE,date=DATE,salt=SALT)


def play(root,harness,kit,first,selected):
    tools=run_path(str(HERE.parent/"starters.py"))
    assert sha256(harness.read_bytes()).hexdigest()=="599018002efdc0c9cefba3a83499e164fe36d1ef9f8f8d5bcd13d9abbe031b27"
    expected=[json.loads((p/"package.json").read_bytes())["notebook"] for p in (HERE,HERE.parents[1]/"ring-stacking/confirmed-moves")]
    assert [sha256(p.read_bytes()).hexdigest() for p in (first,selected)]==expected
    def run(folder,game):
        with folder.with_suffix(".log").open("x") as out:
            subprocess.run([sys.executable,"-B",harness,first,folder,"--official",kit,"--game",game,"--minutes",".5",
                            "--practice-date",DATE,"--practice-seed-salt",SALT,"--hash-frames","--compare-notebook",selected],
                           cwd=harness.parent,stdout=out,stderr=subprocess.STDOUT,check=True)
    run(root/"stock","all")
    initial=tools["check"](root/"stock",**OPTIONS)
    extras={}
    for game,card in initial["games"].items():
        if card["missing_frames"]:
            extras[game]=root/("extra-"+game)
            run(extras[game],game)
    return tools["pack"](root/"stock",extras,root/"opening-public-starters.tar.gz",**OPTIONS)


if __name__=="__main__":
    print(json.dumps(play(*(Path(a).resolve() for a in sys.argv[1:])),indent=2))
