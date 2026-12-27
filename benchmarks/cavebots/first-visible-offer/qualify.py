"""Apply the registered gameplay thresholds to each host's original score sheets."""
import json
from pathlib import Path
import sys
from collections import defaultdict, deque


def check(cases):
    rows={}
    for name,data in cases.items():
        current,candidate=data["selected"],data["trial"]
        expected=149 if name=="march" else 449
        assert current["decisions"]==candidate["decisions"]==expected
        assert current["verified_prior_actions"]==candidate["verified_prior_actions"]==expected-1
        old,new=current["purchases"],candidate["purchases"]
        baseline=defaultdict(deque)
        for purchase in old:
            baseline[(tuple(purchase["point"]),purchase["recipe"])].append(purchase["paid_frame"])
        earlier=[]
        for purchase in new:
            comparable=baseline[(tuple(purchase["point"]),purchase["recipe"])]
            if comparable:
                prior=comparable.popleft()
                if purchase["paid_frame"]<prior:
                    earlier.append({"point":purchase["point"],"recipe":purchase["recipe"],
                                    "seconds":[prior/20,purchase["paid_frame"]/20]})
        rows[name]={"first_payment_s":[p[0]["paid_frame"]/20 if p else None for p in (old,new)],
                    "same_first_building":bool(old and new and all(old[0][k]==new[0][k] for k in ("point","recipe"))),
                    "earlier_payment":bool(earlier),"earlier_matched_purchases":earlier,
                    "excavations":[current["excavated"],candidate["excavated"]],
                    "buildings":[len(old),len(new)],"battle_s":[current["battle_s"],candidate["battle_s"]],
                    "unconfirmed_q":[current["unconfirmed_q"],candidate["unconfirmed_q"]],
                    "common_opening":data["same_pictures_through_first_move"]}
    march=rows["march"]
    development=march["same_first_building"] and march["earlier_payment"] and march["common_opening"]
    fresh=[rows[n] for n in ("april","may")]
    preserved=all(r["common_opening"] and r["battle_s"][1]+.20001>=r["battle_s"][0]
                  and r["unconfirmed_q"][1]<=r["unconfirmed_q"][0]
                  and all(r[k][1]>=r[k][0] for k in ("excavations","buildings")) for r in fresh)
    additional=any(r[k][1]>r[k][0] for r in fresh for k in ("excavations","buildings"))
    faster=any(r["earlier_payment"] for r in fresh)
    return {"maps":rows,"earlier_development_purchase":development,"fresh_outcomes_preserved":preserved,
            "additional_fresh_building_or_excavation":additional,"earlier_fresh_payment":faster,
            "qualified_for_long_games":development and preserved and additional and faster}


if __name__=="__main__":
    root=Path(sys.argv[1])
    print(json.dumps({host:check(json.loads((root/(host+"-results.json")).read_bytes()))
                      for host in ("mac","ubuntu")},indent=2))
