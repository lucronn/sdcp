"""Play or verify one of the two registered independent comparisons."""
import argparse
from datetime import date, timedelta
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
READER = HERE.parent
QUALIFICATION = HERE.parents[2] / "qualification"
SOURCE = "b85f2ae4ace1aacb66022a9896f7d201d1fcc108"
LABELS = ("november","june")
DAYS = {label:str(date(2026,1,1)+timedelta(days=int(SOURCE[i:i+8],16)%365))
        for label,i in zip(LABELS,(0,8),strict=True)}


def prerequisites():
    measurements = json.loads((READER / "measurements.json").read_bytes())
    circuits = json.loads((READER / "circuits.json").read_bytes())
    april = json.loads((READER / "april.json").read_bytes())
    assert all(measurements["hosts"][h]["passed"] for h in ("linux","mac"))
    assert all(circuits[h][m]["passed"] for h in ("linux","mac") for m in ("ordinary","profiled"))
    assert april["passed"]
    return json.loads((READER / "identity.json").read_bytes())


def play(args):
    build = prerequisites()
    installed = json.loads((QUALIFICATION / "identity.json").read_bytes())["parent"]
    assert sha256(args.selected.read_bytes()).hexdigest() == installed
    assert sha256(args.candidate.read_bytes()).hexdigest() == build["candidate"]
    books = {"parent":args.selected,"candidate":args.candidate}
    args.work.mkdir(parents=True,exist_ok=True)
    roles = ("parent","candidate") if args.label=="november" else ("candidate","parent")
    previous = None
    for role in roles:
        slot = args.label+("-selected" if role=="parent" else "-trial")
        run_path(str(QUALIFICATION/"run.py"))["run_job"](
            args.project,args.official,args.work,"mac",slot,role,books,
            day=DAYS[args.label],prior=previous,expected_notebook=installed if role=="parent" else build["candidate"])
        run_path(str(QUALIFICATION/"collect.py"))["collect"](
            args.work,HERE/"mac",args.packer,[slot])
        previous = slot


def result(label):
    build = prerequisites()
    sys.path.insert(0,str(QUALIFICATION))
    check = run_path(str(QUALIFICATION / "check.py"))
    ids = dict(check["IDS"],candidate=build["candidate"],candidate_agent=build["candidate_sources"]["agent.py"])
    return check["paired_games"](label,DAYS[label],label=="june",folder=HERE/"mac",
                                 identities=ids,allow_first_floor_pair=True,include_prefix_timings=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="cmd", required=True)
    trial = commands.add_parser("play")
    inspect = commands.add_parser("verify")
    for sub in (trial,inspect):
        sub.add_argument("label", choices=LABELS)
    for name in ("project","official","selected","candidate","work","packer"):
        trial.add_argument(name,type=Path)
    args = parser.parse_args()
    if args.cmd=="play":
        play(args)
    else:
        print(json.dumps(result(args.label),indent=2))
