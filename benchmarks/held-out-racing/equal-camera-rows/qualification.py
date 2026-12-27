"""Reconcile exact pixels, normal controls, timings and the live score evidence."""
from pathlib import Path
from statistics import median
import json

HERE = Path(__file__).resolve().parent


def read(filename):
    return json.loads((HERE/filename).read_bytes())


def qualify():
    result = {"hosts": {}}
    reference = {}
    for host in ("mac", "ubuntu"):
        clocks = {}
        for camera, turns in (("mixed",149),("ubuntu-race",148)):
            run = read(host+"-"+camera+".json")
            proof = run["proof"]
            assert proof["matching_original"] == proof["decisions"] == turns
            assert proof["pixels"]["unique_images"] > 0 and proof["pixels"]["decision_rows"] == 320*turns
            if camera in reference:
                assert proof == reference[camera]
            reference[camera] = proof
            pairs = run["pairs"]
            assert len(pairs) == 8
            saved = [100*(1-row["trial"]["total_ms"]/row["selected"]["total_ms"]) for row in pairs]
            p95 = {k:median(row[k]["p95_ms"] for row in pairs) for k in ("selected","trial")}
            faster = sum(x>0 for x in saved)
            ok = median(saved) >= 3 and faster >= 6 and p95["trial"] <= 1.1*p95["selected"]
            assert (median(saved),faster,p95,ok) == (run["median_saved_percent"],run["faster_pairs"],run["median_p95_ms"],run["qualifies"])
            clocks[camera] = {"median_cpu_saved_percent":median(saved),"faster_pairs":faster,"qualifies":ok}
        public = read(host+"-public-starters.json")
        assert set(public["games"]) == {"off_line","blarglike","cavebots","asteroid_capitalist"}
        assert public["first_difference"] is None and all(
            r["matching_controls"] == r["verified_requests"] == 149 for r in public["games"].values())
        fresh = read(host+"-fresh.json")
        replay = fresh["selected_on_trial_recording"]
        for role in ("trial","selected"):
            assert fresh[role]["notebook"] == public[{"trial":"revised","selected":"selected"}[role]]
        matched = (replay["status"]=="matched" and replay["matching_controls"]==replay["verified_requests"]==fresh["trial"]["decisions"])
        healthy = all(fresh[role]["missed_decisions"] == fresh[role]["dropped"] == fresh[role]["refused"] == fresh[role]["agent_errors"] == 0
                      and fresh[role]["confirmed_receipts"] == fresh[role]["decisions"]-1 for role in ("trial","selected"))
        result["hosts"][host] = {"timings":clocks,"public_matches":596,"fresh_replayed":replay["matching_controls"],
                                 "fresh_pictured_scores":{r:fresh[r]["score"]["value"] for r in ("trial","selected")},
                                 "fresh_match":matched,"fresh_all_ticks_and_receipts":healthy}
    result["promote"] = all(all(c["qualifies"] for c in h["timings"].values()) and h["fresh_match"] and h["fresh_all_ticks_and_receipts"]
                            for h in result["hosts"].values())
    return result


if __name__ == "__main__":
    print(json.dumps(qualify(),indent=2))
