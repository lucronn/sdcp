"""Verify selection separately from the isolated latency experiment."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def selection():
    package, release, save = (read(name) for name in ("package.json","release.json","hosted.json"))
    gates = {
        "frozen_package": release["notebook"] == package["notebook"] == read("candidate.json")["notebook"]
                          and release["source"] == package["source"] and package["installed_tests"] == 891,
        "private_save": save["release_notebook"] == package["notebook"] and save["status"]=="COMPLETE"
                        and save["is_private"] and not save["enable_internet"] and not save["enable_gpu"]
                        and not save["enable_tpu"] and save["source_cells"]==30
                        and save["compiled_helpers_in_output"]==package["native_helpers"]
                        and len(package["native_helpers"])==6,
    }
    original = read("results.json")["hosts"]
    for host in ("mac","ubuntu"):
        checks = original[host]["checks"]
        gates[host+"_readings"] = all(checks[k] for k in ("full_opening_readings","available_panel","absent_panel"))
        gates[host+"_games"] = checks["serif"] and checks["serif-duplicate"]
        stock = read(host+"-stock.json")
        gates[host+"_stock"] = (stock["passed"] and stock["kit_files"]==102 and len(stock["games"])==4
                                and all(g["matching_pictures"]==g["matching_controls"]==149 for g in stock["games"].values()))
        if host == "ubuntu":
            gates["save_layouts"] = stock["save_layouts"]==["flat","nested"]
        replay = read(host+"-boundaries.json")
        gates[host+"_32_episodes"] = (replay["status"]=="matched" and set(replay["orders"])=={"forward","reverse"}
                                      and all(r["turns"]==r["matches_live"]==r["matches_fresh"]==6418
                                              and r["first_actions_matched"]==32 for r in replay["orders"].values())
                                      and replay["sensitivity"]["first_difference"]["frame"]==48)
    ubuntu = original["ubuntu"]
    gates["worker_cpu"] = (ubuntu["checks"]["isolated_worker"]
                           and ubuntu["medians"]["trial"]["worker_cpu_ms"]<ubuntu["medians"]["previous"]["worker_cpu_ms"])
    paired = read("ubuntu-rematches.json")
    gates["all_three_repeat_games"] = (len(paired["pairs"])==4 and paired["rematches_pass"]
                                       and paired["complete_games"]["trial"]>paired["complete_games"]["previous"])
    downloads = read("public-game.json")["serif"]
    old, new = downloads["previous"], downloads["trial"]
    gates["public_downloads"] = (old["seed"]==new["seed"] and old["opening"]==new["opening"]
                                 and old["rounds"]==0 and (new["rounds"] or 0)>=3
                                 and all(r["pictures"]==596 and r["decisions"]==149 and not any(r["errors"].values())
                                         for r in downloads.values()))
    return dict(notebook=package["notebook"], eligible=all(gates.values()), checks=gates,
                isolated_latency_target_met=ubuntu["checks"]["twenty_percent_faster"],
                public_rounds=[old["rounds"],new["rounds"]], complete_linux_games=paired["complete_games"],
                linux_six_round_games=paired["six_round_games"],linux_full_camera=paired["all_pictures"])


if __name__=="__main__":
    print(json.dumps(selection(),indent=2))
