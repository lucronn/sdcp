"""Decide practice selection from the recorded menu, public-download, stock and replay checks."""
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROLES = ("previous", "trial")


def read(name):
    return json.loads((HERE / name).read_bytes())


def qualification():
    result = read("results.json")
    package, release, hosted = (read(name) for name in ("package.json", "release.json", "hosted.json"))
    assert package["notebook"] == hosted["release_notebook"] == release["notebook"] == read("candidate.json")["notebook"]
    assert package["source"] == release["source"]
    checks = dict(frozen_notebook=package["installed_tests"] == 899,
                  identical_and_faster_regions=result["region_target"], ubuntu_game_target=result["cadence_target"],
                  same_clicks_and_duplicate_veto=result["same_opening_click"] and result["duplicate_withheld"],
                  private_cpu_save=(hosted["status"] == "COMPLETE" and hosted["source_cells"] == 30 and hosted["is_private"]
                                    and not any(hosted[k] for k in ("enable_internet", "enable_gpu", "enable_tpu"))
                                    and hosted["compiled_helpers_in_output"] == package["native_helpers"]
                                    and len(package["native_helpers"]) == 6))
    for host in ("mac", "ubuntu"):
        stock = read(host + "-stock.json")
        checks[host + "_stock"] = (stock["kit_files"] == 102 and len(stock["games"]) == 4 and stock["passed"]
                                   and all(g["matching_pictures"] == g["matching_controls"] == 149
                                           for g in stock["games"].values()))
        if host == "ubuntu":
            checks["both_save_layouts"] = stock["save_layouts"] == ["flat", "nested"]
        replay = read(host + "-boundaries.json")
        checks[host + "_episode_boundaries"] = (replay["status"] == "matched" and set(replay["orders"]) == {"forward","reverse"}
            and all(v["turns"] == v["matches_live"] == v["matches_fresh"] == 6418
                    and v["first_actions_matched"] == 32 for v in replay["orders"].values())
            and replay["sensitivity"]["first_difference"]["frame"] == 48)
    mac = read("mac-games.json")
    assert all(pair["previous"]["seed"] == pair["trial"]["seed"] and pair["previous"]["opening"] == pair["trial"]["opening"]
               for pair in mac.values())
    checks["mac_named_menu"] = (mac["serif"]["trial"]["pictures"] == 596 and mac["serif"]["trial"]["decisions"] == 149
                                and (mac["serif"]["trial"]["rounds"] or 0) >= 3)
    checks["mac_duplicate"] = all(g["clicks"] == 0 for g in mac["serif-duplicate"].values())
    public = read("public-game.json")["serif"]
    old, new = (public[r] for r in ROLES)
    checks["public_downloads"] = (old["seed"] == new["seed"] and old["opening"] == new["opening"]
        and old["rounds"] == 0 and (new["rounds"] or 0) >= 3
        and all(g["pictures"] == 596 and g["decisions"] == 149 and not any(g["errors"].values())
                for g in public.values()))
    return dict(notebook=package["notebook"], installed_tests=package["installed_tests"], checks=checks,
                eligible=all(checks.values()), public_download_rounds={r: public[r]["rounds"] for r in ROLES},
                ubuntu_complete_games=result["complete_games"], ubuntu_six_round_games=result["six_round_games"])


if __name__ == "__main__":
    print(json.dumps(qualification(), indent=2))
