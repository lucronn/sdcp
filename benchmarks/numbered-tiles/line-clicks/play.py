"""Run the pinned Fifteen browser game on a documented line-click brief and clock."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
FIXTURE = run_path(str(HERE.parent / "arrow-direction/play.py"))
CASES = {"clock": (4, 732851, 20), "fresh-three": (3, 960721, 40), "fresh-four": (4, 274913, 40)}
BRIEF = ("Click a tile to slide it toward the blank. A click in the same row or column as the blank "
         "moves all the tiles between the blank and the clicked tile.")


def play(root, upstream, sdk, package, role, case, *, clock_seconds=None):
    side, seed, seconds = CASES[case]
    if clock_seconds is not None:
        seconds = clock_seconds
    folder = root / (case + "-" + role)
    folder.mkdir(parents=True)
    kit = FIXTURE["prepare"](folder, upstream, sdk, side, "click", seed=seed)
    registry = kit/"games.json"
    games = json.loads(registry.read_bytes())
    games["games"]["board"]["controls"] = BRIEF
    registry.write_text(json.dumps(games))
    book = package/"sdcp-contest.ipynb"
    pin = (json.loads((HERE/"release.json").read_bytes()) if role=="previous" else
           json.loads((HERE/"builds.json").read_bytes())["trial"])
    assert sha256(book.read_bytes()).hexdigest()==pin["notebook"]
    with (folder/"practice.log").open("x") as log:
        subprocess.run([sys.executable,FIXTURE["RECORDER"],package/"installed",kit,book,folder/"game","board",
                        "--minutes",str(seconds/60),"--day","2031-06-12","--seed-salt","sliding-board"],
                       stdout=log,stderr=subprocess.STDOUT,check=True)
    assert json.loads((folder/"game/notebook/listening.json").read_bytes())["notebook_sha256"]==pin["notebook"]
    print(folder.name,flush=True)


if __name__=="__main__":
    p=ArgumentParser(description=__doc__)
    for n in ("output","upstream","organizer","package"):
        p.add_argument(n,type=lambda s:Path(s).resolve())
    p.add_argument("role",choices=("previous","trial"))
    p.add_argument("cases",nargs="+",choices=CASES)
    p.add_argument("--clock-seconds",type=int)
    a=p.parse_args()
    for case in a.cases:
        play(a.output,a.upstream,a.organizer,a.package,a.role,case,clock_seconds=a.clock_seconds)
