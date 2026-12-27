"""Compare the preregistered first runs. The development course cannot supply a win."""
from pathlib import Path
import json

HERE=Path(__file__).resolve().parent


def qualify():
    hosts={}
    for host in ("mac","ubuntu"):
        results={c:json.loads((HERE/(host+"-"+c+".json")).read_bytes()) for c in ("standard","a","b")}
        cards={}
        for case,run in results.items():
            old,new=run["selected"],run["trial"]
            assert old["opening"]==new["opening"]
            assert old["notebook"]!=new["notebook"]
            expected_ticks=149 if case=="standard" else 224
            complete=all(r["decisions"]==expected_ticks and not any(r[k] for k in (
                         "missed_decisions","refused","agent_errors","dropped"))
                         and r["receipts"]==expected_ticks-1 for r in (old,new))
            cards[case]={"opening":old["opening"],"seed":old["course"]["seed"] if old["course"] else None,
                         "points":[old["score"]["value"],new["score"]["value"]],
                         "crashes":[len(old["crash_scores"]),len(new["crash_scores"])],
                         "green_frames":[old["stripe"].get("green",0),new["stripe"].get("green",0)],
                         "decisions":[old["decisions"],new["decisions"]],
                         "first_different_action":run["comparison"]["first_action"],"complete":complete}
        assert len({r["opening"] for r in cards.values()})==3
        evaluated=[cards[c] for c in ("a","b")]
        checks={"at_least_one_higher_score":any(r["points"][1]>r["points"][0] for r in evaluated),
                "no_lower_score":all(r["points"][1]>=r["points"][0] for r in evaluated),
                "no_added_crash":all(r["crashes"][1]<=r["crashes"][0] for r in evaluated),
                "all_scheduled_decisions":all(r["complete"] for r in evaluated)}
        hosts[host]={"courses":cards,"checks":checks,"passed":all(checks.values())}
    return {"hosts":hosts,"qualifies_for_full_public_test":all(r["passed"] for r in hosts.values())}


if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
