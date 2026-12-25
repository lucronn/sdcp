"""Recompute the timing, fresh-game and release checks from the published measurements."""
import json
from math import isclose
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def replay(host, case):
    data = read(f"{host}-{case}.json")
    readings = data["trace"]
    previous, trial = (readings[r] for r in ("previous","trial"))
    turns, frames = (2999,11996) if case=="hard" else (149,596)
    if previous["sample_trace"] != trial["sample_trace"]:
        raise ValueError("Color, coordinate, clock or phase trace differs")
    times = {}
    for role, trace in readings.items():
        assert (trace["decisions"],trace["frames"],trace["sample_count"]) == (turns,frames,frames-1)
        runs = data["runs"][role]
        assert len(runs) == 7 and all(len(r["per_turn_ns"]) == turns for r in runs)
        totals = [sum(r["per_turn_ns"])/1e6 for r in runs]
        assert all(isclose(t,r["total_cpu_ms"]) for t,r in zip(totals,runs,strict=True))
        times[role] = median(totals)
        assert isclose(times[role],data["median_callback_total_ms"][role])
    saving = 100 * (1-times["trial"]/times["previous"])
    assert isclose(saving, data["percent_less"])
    return {"moves":turns,"readings":trial["sample_count"],"median_cpu_ms":times,"percent_less":saving,
            "decodes":{role:s["band_reads"] for role,s in readings.items()},
            "met_target":saving >= 15 and 0 < trial["band_reads"] < previous["band_reads"]}


def check():
    pins = read("release.json")
    package = read("package.json")
    hosted = read("hosted.json")
    assert pins["source"]==package["source"] and pins["notebook"]==hosted["release_notebook"]==package["notebook"]
    shipped = (package["installed_tests"]>=873 and hosted["status"]=="COMPLETE" and hosted["is_private"]
               and not hosted["enable_internet"] and hosted["source_cells"]==27
               and hosted["compiled_helpers_in_output"]==package["native_helpers"])
    report = {"notebook":pins["notebook"],"hosted_and_installed":shipped,"hosts":{}}
    eligible = shipped
    for host in ("mac","ubuntu"):
        timing = {case:replay(host,case) for case in ("easy","hard")}
        fresh = read(host+"-fresh.json")
        games = fresh["games"]
        previous, trial = (games[r] for r in ("previous","trial"))
        rounds = {k:r["completed"] for k,r in games.items()}
        live = (fresh["passed"] and previous["seed"]==trial["seed"] and previous["opening"]==trial["opening"]
                and rounds["previous"]==rounds["trial"] and rounds["trial"]>=6
                and all(r["frames"]==1196 and r["decisions"]==299 for r in games.values()))
        roster = read(host+"-stock.json")
        stock = (roster["passed"] and roster["kit_files"]==102 and len(roster["games"])==4
                 and all(g["matching_controls"]==g["matching_pictures"]==149 for g in roster["games"].values())
                 and (host!="ubuntu" or roster["save_layouts"]==["flat","nested"]))
        rehearsal = read(host+"-boundaries.json")
        orders = rehearsal["orders"]
        boundaries = (rehearsal["status"]=="matched" and set(orders)=={"forward","reverse"}
                      and all(s["turns"]==s["matches_live"]==s["matches_fresh"]==6418 and s["first_actions_matched"]==32
                              for s in orders.values()) and rehearsal["sensitivity"]["first_difference"]["frame"]==48)
        report["hosts"][host] = {"replay":timing,"fresh_rounds":rounds,"fresh_passed":live,"stock_passed":stock,"episode_boundaries_passed":boundaries}
        eligible = eligible and live and stock and boundaries and all(r["met_target"] for r in timing.values())
    report["eligible"] = eligible
    return report


if __name__=="__main__":
    result=check()
    print(json.dumps(result,indent=2))
    if not result["eligible"]:
        raise SystemExit(1)
