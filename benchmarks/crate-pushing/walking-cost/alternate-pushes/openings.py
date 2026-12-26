"""Check every planned walk and push from the ten archived opening pictures."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path
from statistics import median
from time import process_time_ns

HERE = Path(__file__).resolve().parent
COST = HERE.parent
reader = run_path(str(COST / "transfer.py"))


def compare(previous, candidate):
    maps = json.loads((COST / "openings/maps.json").read_bytes())
    modules = [reader["load_module"]("footsteps_" + name, src / "crate_puzzle.py")
               for name, src in (("previous", previous), ("candidate", candidate))]
    results = {}
    for index in range(3, 13):
        item = maps[str(index)]
        jpeg = (COST / "openings" / f"{index:02d}.jpg").read_bytes()
        assert sha256(jpeg).hexdigest() == item["jpeg_sha256"]
        a, b = [reader["solve"](module, jpeg, item["rows"]) for module in modules]
        assert a["status"] == b["status"] == "verified route"
        assert a["walks"] + a["pushes"] >= b["walks"] + b["pushes"]
        boards = [module.read_board(jpeg)[0] for module in modules]
        times = [[], []]
        for repeat in range(9):
            for i in ((0, 1) if repeat % 2 == 0 else (1, 0)):
                start = process_time_ns()
                search = modules[i].PushSearch(boards[i])
                for _ in range(200):
                    if search.advance():
                        break
                else:
                    raise AssertionError("No completed route")
                times[i].append(round((process_time_ns() - start) / 1e6, 3))
        results[str(index)] = dict(previous=a, candidate=b, opening=item["jpeg_sha256"],
                                   planning_cpu_ms=times, median_planning_cpu_ms=[median(t) for t in times])
    return results


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("previous", "candidate", "output"):
        p.add_argument(name, type=Path)
    args = p.parse_args()
    rows = compare(args.previous, args.candidate)
    args.output.write_text(json.dumps(rows, indent=2) + "\n")
    for level, row in rows.items():
        print(level, [(row[k]["walks"], row[k]["pushes"]) for k in ("previous","candidate")], row["median_planning_cpu_ms"])
