"""Play or recount fresh, matched keyboard puzzles through the public organizer."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/"keyboard-shortcuts"))
from experiment import play,measure,export

CASES={"tile":(4,4,814651,"tile",60),"gap":(4,4,239764,"gap",60)}

def live(root,kit,selected,trial,upstream):
    games=root/"games"
    for case,order in (("tile",("selected","trial")),("gap",("trial","selected"))):
        for role in (*order,"reference"):
            play(games,upstream,kit,trial if role=="trial" else selected,case,role,cases=CASES,study=HERE)
        export(games,case,root/(case+".tar.gz"))
        result=recount(games,case,kit,selected/"installed",root/(case+"-score"))
        print(case,result["equivalent"],flush=True)

def recount(games,case,kit,source,out):
    result=measure(games,case,kit,source,out,cases=CASES,study=HERE)
    runs=result["runs"]
    ok=all(r["turns"]==299 and r["clean_clock"] and not r["faults"]
           and not r["dropped"] and not r["refused"] and r["won_s"] is not None
           and r["consecutive_solved_readings"]>=2 and r["changed_after_win"]==0 for r in runs.values())
    a,b=runs["selected"],runs["trial"]
    result["equivalent"]=(ok and result["passed"] and result["matching_live_moves"]==299
                          and a["won_s"]==b["won_s"] and a["confirmed_swaps"]==b["confirmed_swaps"]
                          and a["initial"]==b["initial"] and a["final"]==b["final"])
    (out/"result.json").write_text(json.dumps(result,indent=2)+"\n")
    return result

if __name__=="__main__":
    parser=ArgumentParser(description=__doc__)
    for name in ("root","kit","selected","trial","upstream"):
        parser.add_argument(name,type=lambda s:Path(s).resolve())
    live(**vars(parser.parse_args()))
