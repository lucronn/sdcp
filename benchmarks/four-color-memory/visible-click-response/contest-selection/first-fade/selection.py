"""Check the registered gameplay evidence together with the current contest release checks."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE / name).read_bytes())


def evaluate():
    package, saved, candidate = map(read, ("package.json","hosted.json","candidate.json"))
    checks = {"notebook_and_private_save":
              package["notebook"] == saved["release_notebook"] == candidate["notebook"]
              and saved["status"] == "COMPLETE" and saved["is_private"] and not saved["enable_internet"]
              and saved["compiled_helpers_in_output"] == package["native_helpers"] and saved["source_cells"] == 27
              and saved["output"]["rows"] == [{"game_id":"placeholder","score":0.0}]
              and package["installed_tests"] >= 870}
    traces = read("opening-replays.json")["cases"]
    checks["original_openings"] = (len(traces) == 8 and
        {player: sum(c["moves"][-1]["action"][0] == "click" for c in traces if c["player"] == player)
         for player in ("before","after")} == {"before":2,"after":4})
    for host in ("mac","ubuntu"):
        fresh = read(host+"-fresh.json")
        checks[host+"_fresh_normal"] = (fresh["complete"] and fresh["normal_passed"] and
            all(fresh["cases"][key]["after"]["rounds"] >= max(3,fresh["cases"][key]["before"]["rounds"])
                for key in ("easy","hard")))
        pair = fresh["cases"]["delayed-easy"]
        checks[host+"_first_flash"] = (fresh["live_recovery"] and pair["before"]["rounds"] == 0 and
            pair["after"]["rounds"] >= 3 and all(r["decisions"] == 149 and r["pictures"] == 596 for r in pair.values()))
        replay = read(host+"-crossed.json")
        checks[host+"_same_inputs"] = (replay["both_recovered"] and all(
            len(c["wire_sha256"]) == 5 and c["recovery"] for c in replay["cameras"].values()))
        standard = read(host+"-stock.json")
        checks[host+"_standard"] = (standard["passed"] and standard["kit_files"] == 102 and len(standard["games"]) == 4
            and all(g["matching_controls"] == g["matching_pictures"] == 149 and g["qualifies"]
                    for g in standard["games"].values()))
        if host == "ubuntu":
            checks["save_layouts"] = standard["save_layouts"] == ["flat","nested"]
        replay = read(host+"-boundaries.json")
        checks[host+"_boundaries"] = (replay["status"] == "matched"
            and set(replay["orders"]) == {"forward","reverse"}
            and all(o["turns"] == o["matches_live"] == o["matches_fresh"] == 6418 and o["first_actions_matched"] == 32
                    for o in replay["orders"].values()) and replay["sensitivity"]["first_difference"]["frame"] == 48)
    return {"notebook":package["notebook"],"checks":checks,"eligible":all(checks.values())}


if __name__=="__main__":
    report=evaluate()
    print(json.dumps(report,indent=2))
    if not report["eligible"]:
        sys.exit(1)
