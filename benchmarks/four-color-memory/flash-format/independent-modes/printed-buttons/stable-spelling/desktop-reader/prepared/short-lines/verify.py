"""Recompute the registered timing and game comparisons from the recorded runs."""
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def assess(host):
    timings = read(f"{host}-readings.json")
    rows = timings["eight_pairs"]
    assert len(rows) == 8
    assert all(list(pair) == (["previous","trial"] if i%2==0 else ["trial","previous"])
               for i,pair in enumerate(rows))
    def outputs(record):
        return record["point"], [(c["tsv"],c["words"],c["size"]) for c in record["calls"]]
    identical = all(len(pair["trial"]["calls"])==4 and outputs(pair["previous"])==outputs(pair["trial"])
                    and pair["trial"]["point"] is not None for pair in rows)
    stats = {role:{key:median(pair[role][key] for pair in rows) for key in
                   ("decision_ms","worker_ms","worker_cpu_ms","worker_threads")} for role in ("previous","trial")}
    saving = 1 - stats["trial"]["decision_ms"]/stats["previous"]["decision_ms"]
    panels = timings["panels"]
    originals = json.loads((HERE.parents[1]/"fresh-panel.json").read_bytes())["cases"]
    gates = {}
    for condition, records in panels.items():
        expected = [dict(camera=r["camera"], point=r["trial" if condition=="available" else "previous"]["point"])
                    for r in originals]
        gates[condition+"_panel"] = (len(expected)==24 and records["previous"]["rows"]==records["trial"]["rows"]==expected
                                    and all(r["ready"]==(condition=="available") for r in records.values()))
    gates["full_opening_readings"] = identical
    if host == "ubuntu":
        gates["isolated_worker"] = timings["isolated_worker_limit"] is True
        gates["twenty_percent_faster"] = saving >= .20
    games = read(f"{host}-games.json")
    results = {}
    for case, pair in games.items():
        assert pair["previous"]["seed"]==pair["trial"]["seed"] and pair["previous"]["opening"]==pair["trial"]["opening"]
        r = pair["trial"]
        complete = r["decisions"]==149 and r["pictures"]==596 and not any(r["errors"].values())
        if case=="serif":
            first = next(iter(r["camera"].get("actions", [])), {})
            gates[case] = complete and first.get("target")=="Easy Mode" and first.get("requested")==4 and (r["rounds"] or 0)>=3
        else:
            assert case=="serif-duplicate"
            gates[case] = complete and r["clicks"]==0 and r["rounds"]==0
        results[case] = {role:{k:v[k] for k in ("pictures","decisions","first_reply_ms","rounds","clicks")}
                         for role,v in pair.items()}
    assert set(results)=={"serif","serif-duplicate"}
    return dict(checks=gates, medians=stats, decision_reduction_percent=round(100*saving,2), games=results)


if __name__ == "__main__":
    hosts = {name:assess(name) for name in ("mac","ubuntu")}
    print(json.dumps(dict(notebook=read("candidate.json")["notebook"],
                          registered_checks_pass=all(all(h["checks"].values()) for h in hosts.values()),
                          hosts=hosts), indent=2))
