"""Evaluate the registered selection from the two hosts' independent measurements."""
import json
from pathlib import Path
import sys


def read(path):
    return json.loads(path.read_bytes())


def decide(study):
    package, save = read(study / "package.json"), read(study / "hosted.json")
    if package["notebook"] != save["release_notebook"]:
        raise ValueError("The private save comes from a different candidate")
    checks = {"saved_notebook": save["status"] == "COMPLETE" and save["source_cells"] == 27
              and save["compiled_helpers_in_output"] == package["native_helpers"]
              and save["is_private"] and not save["enable_internet"]
              and save["output"]["rows"] == [{"game_id": "placeholder", "score": 0.0}]}
    for host in ("mac", "ubuntu"):
        cases = read(study / (host + "-fresh.json"))
        memory = cases["games"]
        checks[host + "_fresh_memory"] = (
            set(memory) == {"easy", "hard"} and cases["matched_opening_and_seed"] and cases["complete"]
            and all(g["trial"]["rounds"] >= max(3, g["memory"]["rounds"])
                    and g["trial"]["rounds"] > g["selected"]["rounds"]
                    and all(r["decisions"] == 149 and r["photos"] == 596 for r in g.values())
                    for g in memory.values())
        )
        circuit = read(study / (host + "-stock.json"))
        items = circuit["games"].values()
        checks[host + "_standard_games"] = (
            circuit["kit_files"] == 102 and len(items) == 4
            and all(g["qualifies"] and g["matching_controls"] == g["matching_pictures"] == 149 for g in items)
        )
        if host == "ubuntu":
            checks["ubuntu_save_layouts"] = circuit["save_layouts"] == ["flat", "nested"]
        boundary = read(study / (host + "-boundaries.json"))
        checks[host + "_complete_replay"] = (
            boundary["status"] == "matched" and set(boundary["orders"]) == {"forward", "reverse"}
            and all(o["turns"] == o["matches_fresh"] == o["matches_live"] == 6418
                    and o["first_actions_matched"] == 32 for o in boundary["orders"].values())
            and boundary["sensitivity"]["first_difference"]["frame"] == 48
        )
    return {"release": "contest-memory-paddle", "notebook": package["notebook"],
            "eligible": all(checks.values()), "checks": checks}


if __name__ == "__main__":
    root = Path(sys.argv[1])
    result = decide(root)
    print(json.dumps(result, indent=2))
    if not result["eligible"]:
        raise SystemExit(1)
