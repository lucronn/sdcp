"""Compare all four regular practice games to the currently selected notebook."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
BENCHMARKS=HERE.parents[1]
sys.path.insert(0,str(BENCHMARKS/"crate-pushing/goal-check"))
from roster import read, read_circuit, compare_circuits, retain_circuit


def report():
    ids=read(HERE/"picture-fit/identity.json")
    before=read_circuit(BENCHMARKS/"racing-health/pictured-road/public-games",ids["installed"])
    after=read_circuit(HERE/"public-games",ids["trial"])
    return compare_circuits(before,after)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--retain",type=Path)
    parser.add_argument("--check",action="store_true")
    args=parser.parse_args()
    if args.retain:
        retain_circuit(args.retain,HERE/"public-games",read(HERE/"picture-fit/identity.json")["trial"])
    out=report()
    if args.check:
        assert out==read(HERE/"public-games.json")
    print(json.dumps(out,indent=2))
