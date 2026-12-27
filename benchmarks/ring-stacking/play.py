"""Play the pinned notebooks and retain the first result of each organizer run."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

from stage import stage
from verify import CASES, verify

HERE=Path(__file__).resolve().parent
BASE=HERE.parent/"cavebots/sampled-block-votes/dig-rows/nearby"


def play(project, sdk, selected, trial, root, cases):
    pins={role:json.loads((folder/"package.json").read_bytes())["notebook"]
          for role,folder in (("release",BASE),("trial",HERE))}
    books={"release":selected, "trial":trial}
    assert all(sha256(book.read_bytes()).hexdigest()==pins[role] for role,book in books.items())
    root.mkdir(parents=True,exist_ok=True)
    for case in cases:
        seconds,_,date,salt=CASES[case]
        kit=root/("kit-"+case)
        stage(sdk,root/"upstream.tgz",kit,case)
        for role in (("trial","release") if case=="four" else ("release","trial")):
            name=role+"-"+case
            game=root/name
            with (root/(name+".log")).open("x") as log:
                subprocess.run([sys.executable,"-B",HERE.parent/"unfamiliar-paddle/play.py",project,kit,books[role],game,
                                "board","--day",date,"--seed-salt",salt,"--minutes",str(seconds/60)],
                               stdout=log,stderr=subprocess.STDOUT,check=True)
            card=verify(game,case,pins[role])
            (root/(name+".json")).write_text(json.dumps(card,indent=2)+"\n")
            print(name,card["complete_schedule"],len(card["transfers"]),card["first_final_s"],flush=True)


if __name__=="__main__":
    play(*(Path(s).resolve() for s in sys.argv[1:6]), sys.argv[6:] or ["wide","narrow","four"])
