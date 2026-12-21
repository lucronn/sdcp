"""Verify the frozen candidate in the registered Breakout holdover and the installed repeat."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent))
from results import measure, read
from score import read_game


def breakout_check():
    ids=read(HERE/"picture-fit/identity.json")
    r=measure("bricks",HERE/"breakout",ids["trial"])
    old=read(HERE.parent/"results.json")["bricks"]["trial"]
    return dict(previous=old,trial=r,qualifies=(not r["missing_decision_frames"]
        and r["verified_movement_s"] is not None and r["verified_movement_s"]<=4
        and r["first_confirmed_brick_loss_s"] is not None and r["start_requests_s"]==old["start_requests_s"]))


def installed_check():
    ids=read(HERE/"picture-fit/identity.json")
    r=read_game(HERE/"installed-repeat",ids["trial"],"D")
    before=read(HERE/"outcomes.json")["D-fit"]
    metrics=("decisions","steering","placements","cleared_rows","seed","viewport")
    return dict(trial={k:before[k] for k in metrics},installed={k:r[k] for k in metrics},
                qualifies=(not r["missing"] and r["steering"]>0 and r["placements"]>=3 and
                    r["cleared_rows"]>=before["cleared_rows"] and r["seed"]==before["seed"]))


if __name__=="__main__":
    cli=ArgumentParser(description=__doc__)
    cli.add_argument("study",choices=("breakout","installed"))
    cli.add_argument("--check",action="store_true")
    a=cli.parse_args()
    result=breakout_check() if a.study=="breakout" else installed_check()
    if a.check:assert result==read(HERE/(a.study+"-check.json"))
    print(json.dumps(result,indent=2))
