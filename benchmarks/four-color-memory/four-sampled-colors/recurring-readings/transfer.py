"""Check both unchanged readers on fresh recordings from two independent keyboard-start boards."""
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
FAMILY = HERE.parents[1] / "flash-format"
sys.path.insert(0,str(FAMILY))
from stage_boards import stage

DAY, SALT = "2029-05-14", "recurring-independent-colors"


def run(root, kit, previous, trial):
    root.mkdir()
    cases={}
    for name in ("added-fresh","replay-fresh"):
        board, camera = root/("kit-"+name), root/name
        stage(name,kit,board)
        with (root/(name+".log")).open("wb") as log:
            subprocess.run([sys.executable,BENCH/"unfamiliar-paddle/play.py",previous/"installed",board,
                            previous/"sdcp-contest.ipynb",camera,"memory","--minutes",".5",
                            "--day",DAY,"--seed-salt",SALT],stdout=log,stderr=subprocess.STDOUT,check=True)
        stats={}
        for role,package in (("previous",previous),("trial",trial)):
            output=subprocess.check_output([sys.executable,HERE.parent/"replay.py","--one",package/"installed",kit,camera,
                                           "--role",role,"--trace","--builds",HERE/"builds.json"])
            stats[role]=json.loads(output)
        assert stats["previous"]["sample_trace"]==stats["trial"]["sample_trace"]
        archive=root/(name+".tar.gz")
        run_path(str(BENCH/"mixed-practice-roster/evidence.py"))["archive"](camera,archive)
        cases[name]={"readers":stats,"archive":archive.name,"sha256":sha256(archive.read_bytes()).hexdigest()}
        print(name, {k:r["band_reads"] for k,r in stats.items()}, flush=True)
    (root/"transfer.json").write_text(json.dumps(cases,indent=2)+"\n")


if __name__=="__main__":
    run(*(Path(a).resolve() for a in sys.argv[1:]))
