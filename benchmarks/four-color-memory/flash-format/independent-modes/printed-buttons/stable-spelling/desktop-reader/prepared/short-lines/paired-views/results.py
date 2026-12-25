"""Report the registered experiment separately from practice selection."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/name).read_bytes())


def results():
    game=read("ubuntu-games.json")
    package,hosted=read("package.json"),read("hosted.json")
    assert package["source"]==read("release.json")["source"]
    assert package["notebook"]==read("candidate.json")["notebook"]==hosted["release_notebook"]
    checks={}
    for host in ("mac","ubuntu"):
        reading=read(host+"-readings.json")
        checks[host+"_exact_readings"]=reading["identical"] and reading["all_overlap"] and all(reading["panel_checks"].values())
        stock=read(host+"-stock.json")
        checks[host+"_stock"]=(stock["passed"] and stock["kit_files"]==102 and len(stock["games"])==4
                and all(g["matching_pictures"]==g["matching_controls"]==149 for g in stock["games"].values()))
        if host=="ubuntu":
            checks["both_offline_save_layouts"]=stock["save_layouts"]==["flat","nested"]
    checks["ubuntu_decision_time"]=game["ubuntu_timing_pass"]
    checks["private_offline_save"]=(hosted["status"]=="COMPLETE" and hosted["is_private"] and hosted["source_cells"]==30
        and not any(hosted[k] for k in ("enable_internet","enable_gpu","enable_tpu"))
        and len(hosted["compiled_helpers_in_output"])==6 and hosted["compiled_helpers_in_output"]==package["native_helpers"])
    recovery=read("mac-recovery.json")
    checks["companion_failures"]=(len(recovery)==2 and {r["condition"] for r in recovery}=={"missing","exited"}
        and all(r["negatives_withheld"]==12 and r["point"]==[.4328125,.35096153846153844] for r in recovery))
    actual=read("public-game.json")["serif"]
    checks["public_downloads"]=(actual["previous"]["opening"]==actual["trial"]["opening"]
                and actual["previous"]["seed"]==actual["trial"]["seed"]
                and all(r["pictures"]==596 and r["decisions"]==149 and not any(r["errors"].values()) for r in actual.values())
                and (actual["trial"]["rounds"] or 0)>=3)
    checks["complete_timed_games"]=game["game_check"]
    checks["unique_and_duplicate_controls"]=game["same_opening_click"] and game["duplicate_withheld"]
    return dict(notebook=package["notebook"],installed_tests=package["installed_tests"],checks=checks,
                practice_status="experimental" if not checks["complete_timed_games"] else "requires full boundary check",
                ubuntu_complete_games=game["complete_games"],ubuntu_six_round_games=game["six_round_games"],
                ubuntu_full_camera=game["all_pictures"],
                public_download_rounds={k:v["rounds"] for k,v in actual.items()},
                boundary_replay="not run for this release")


if __name__=="__main__":
    print(json.dumps(results(),indent=2))
