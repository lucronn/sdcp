"""Compare real selected/trial flight ledgers, game earnings and callback time on one host."""
import argparse
import json
from pathlib import Path
import runpy
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / "flight-opening-relay"), str(HERE.parent / "four-games")]
from history import GAME
from measure import measure

flight_score = runpy.run_path(str(HERE.parent/"four-games/check.py"))["flight_score"]


def read_run(path, role, ids, host):
    receipt = measure(path,"alone",participant=(ids[role],ids[role+"_agent"]),host=host)
    with tarfile.open(path) as t:
        def get(name):
            return t.extractfile(GAME+"/"+name).read()
        turns = [json.loads(line) for line in get("turns.jsonl").splitlines()]
        timing = [json.loads(line) for line in get("decision-timings.jsonl").splitlines()]
        practice = json.loads(get("practice.json"))
    panel = [dict(frame=r["frame"], scene="menu" if r.get("menu") else "",
                  cash=r.get("cash") if r.get("cash") is not None else "",
                  ships=r.get("ships") if r.get("ships") is not None else "",
                  result_cash=r.get("result_cash") if r.get("result_cash") is not None else "") for r in turns]
    dollars = flight_score(panel)
    assert dollars==practice["flight_earnings"]["confirmed_dollars"]
    first_position = next((r["frame"] for r in turns if any("x" in s for s in r["params"].get("steps",[]))),None)
    cutoff = {} if first_position is None else next(c for c in timing if c["frame"]==first_position)
    stats = receipt["games"][GAME]
    clean = stats["delivered"]==149 and not stats["missing"] and not any(stats[k] for k in ("errors","drops","refused","replaced"))
    return dict(opening=receipt["opening"], delivery=stats, clean=clean, confirmed_dollars=dollars,
                first_pointer_gameplay_frame=first_position,
                first_pointer_gameplay_relay_ms=cutoff.get("relay_ms")),turns


def compare(host, first, second):
    ids = json.loads((HERE/"identity.json").read_bytes())
    old, a = read_run(first,"parent",ids,host)
    new, b = read_run(second,"candidate",ids,host)
    def signature(r):
        return (r["frame"],r["image_sha256"],r["tool"],r["params"])
    prefix = next((i for i,(r,s) in enumerate(zip(a,b)) if signature(r)!=signature(s)),min(len(a),len(b)))
    return dict(host=host, parent=old,candidate=new, identical_starting_pictures_and_actions=prefix,
                same_full_ledger=prefix==len(a)==len(b), same_seed=old["opening"]["seed"]==new["opening"]["seed"])


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("host",choices=("mac","linux"))
    parser.add_argument("parent",type=Path)
    parser.add_argument("candidate",type=Path)
    args=parser.parse_args()
    print(json.dumps(compare(args.host,args.parent,args.candidate),indent=2))
