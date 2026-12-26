"""Decide from the published per-host clocks, original core traces, live games and starter circuits."""
from pathlib import Path
from statistics import median
import json

HERE=Path(__file__).resolve().parent
def read(name):
    return json.loads((HERE/name).read_bytes())

def qualify():
    host={}
    for name in ("mac","ubuntu"):
        bench=read(name+"-timing.json");race=read(name+"-live.json");roster=read(name+"-roster.json")
        rows=bench["timings"]
        assert [r["role"] for r in rows]==["release","trial","trial","release","trial","release","release","trial"]
        for role in ("release","trial"):
            observed=median(r["cpu_ms"] for r in rows if r["role"]==role)
            assert observed==bench["median_cpu_ms"][role]
        assert all(r["turns"]==2999 and r["actions_sha256"]==bench["games"]["stock"]["actions_sha256"] for r in rows)
        assert bench["system"]=={"mac":"Darwin","ubuntu":"Linux"}[name]
        matched=all(r["direct"]>0 and r["direct"]+r["fallback"]==r["landmark_reads"] for r in bench["games"].values())
        results=race["score"]
        host[name]={"percent":bench["reduction_percent"],"whole_player_cpu":bench["reduction_percent"]>=5,
                    "landmarks_and_steering":matched and sum(r["turns"] for r in bench["games"].values())==4198,
                    "live":race["matching_turns"] and race["matching_frame_count"] and race["complete_and_reproduced"]
                           and results["release"]==results["trial"],
                    "starters":roster["passed"] and len(roster["games"])==4,
                    "saves":name=="mac" or roster["save_layouts"]==["flat","nested"]}
    same=read("mac-timing.json")["games"]==read("ubuntu-timing.json")["games"]
    return {"hosts":host,"same_camera_results_across_hosts":same,
            "eligible":same and all(all(row[k] for k in ("whole_player_cpu","landmarks_and_steering","live","starters","saves")) for row in host.values())}

if __name__=="__main__":
    print(json.dumps(qualify(),indent=2))
