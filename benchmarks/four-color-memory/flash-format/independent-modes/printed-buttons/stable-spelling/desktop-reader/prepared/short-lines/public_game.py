"""Run the two verified public downloads on the registered serif opening."""
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
TRIAL = run_path(str(HERE/"run.py"))
games = TRIAL["games"]
optics = TRIAL["OPTICS"]


def play(root, previous, candidate, kit, offline, output, *, study=HERE):
    pins = {"previous":games.read(games.SELECTED/"release.json"),"trial":games.read(study/"release.json")}
    for role, package in (("previous",previous),("trial",candidate)):
        staged = games.read(package/"stage.json")
        if staged["verified_files"]!=102 or any(staged[k]!=pins[role][k] for k in ("notebook","source")):
            raise ValueError("Expected a clean installation of each public download")
    cases = TRIAL["contest_check"].CASES
    games.run(root,kit,previous,candidate,offline,only="serif",fixtures=cases,builds=pins,
              prepare_board=TRIAL["contest_check"].typography)
    games.score(root,output,only="serif",fixtures=cases,builds=pins,headings=games.read(optics/"headings.json"),kit=kit)


if __name__=="__main__":
    from argparse import ArgumentParser
    cli=ArgumentParser(description=__doc__)
    for field in ("root","previous","candidate","kit","offline","output"):
        cli.add_argument(field,type=Path)
    cli.add_argument("--paired-views",action="store_true")
    args=cli.parse_args()
    play(*(getattr(args,field).resolve() for field in ("root","previous","candidate","kit","offline","output")),
         study=HERE/"paired-views" if args.paired_views else HERE)
