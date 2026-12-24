"""Grade the actual covered games, normal controls, and Linux notebook saves."""
from argparse import ArgumentParser
import json
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from fixture import BENCH
from measure import inspect, read


def boards(root, model):
    calls = {}
    for key in read(root/"fixtures.json"):
        pair = {}
        for role in ("selected","trial"):
            pair[role] = inspect(root/f"{key}-{role}", model, 30,build_record=HERE/"builds.json")
        old, new = pair["selected"],pair["trial"]
        assert old["opening"] == new["opening"] and old["seed"] == new["seed"]
        pair["qualified"] = (old["arrows"] == 0 and old["win"] is None and new["win"] is not None
                             and new.get("first_walk",{}).get("exposed_target") is True
                             and new["visible_targets"] == new["crates"] - 1
                             and all(p["decisions"] == 149 and p["pictures"] == 596
                                     and not p["missing_decisions"] and not p["missing_pictures"] for p in (old,new)))
        calls[key] = pair
    assert len(calls) == 2
    return calls


def report(puzzles, stock, previous, notebook, package, model):
    pins = read(HERE/"builds.json")
    runner = run_path(str(BENCH/"submission-output/public-roster/hosted-linux/qualification.py"))
    before,after = (runner["read_circuit"](path,pins[role]["notebook"]) for path,role in
                    ((previous,"selected"),(stock/"current","trial")))
    compared = runner["compare_circuits"](before,after)
    results = boards(puzzles,model)
    layouts = None
    if (stock/"saves").is_dir():
        layouts = runner["verify_saves"](stock/"saves",pins["trial"],notebook,read(package)["native_helpers"])
    return dict(boards=results,standard_games=compared,save_layouts=layouts,
                passed=all(row["qualified"] for row in results.values()) and all(row["qualifies"] for row in compared.values()))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    for name in ("puzzles","stock","previous","notebook","package","model","output"):
        p.add_argument(name,type=Path)
    a=p.parse_args()
    result=report(a.puzzles,a.stock,a.previous,a.notebook,a.package,a.model)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print("Passed",result["passed"],"saves",result["save_layouts"])
    for index,row in result["boards"].items():
        print(index,row["qualified"],row["trial"]["win"])
