"""Compare the prior and current trial on the three frozen, controlled memory games."""
from argparse import ArgumentParser
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import GOAL, evaluate, read, read_game


def measure(previous, current):
    labels = read(HERE.parent / "labels.json")
    builds = read(HERE / "builds.json")
    results = {}
    for case in ("only-new", "show-all", "ambiguous"):
        old = previous / (case + "-trial")
        new = current / ("regression-" + case)
        pair = [evaluate(folder, case, role, labels, builds)
                for folder, role in ((old, "previous"), (new, "trial"))]
        before, after = pair
        assert before["seed"] == after["seed"] and before["opening"] == after["opening"]
        frames_a, turns_a, _ = read_game(old, GOAL)
        frames_b, turns_b, _ = read_game(new, GOAL)
        same_controls = sum((a["tool"], a["params"]) == (b["tool"], b["params"])
                            for a, b in zip(turns_a, turns_b, strict=True))
        row = dict(seed=before["seed"],opening=before["opening"],
                   rounds=[b["completed"] for b in pair],accepted_clicks=[b["accepted_clicks"] for b in pair],
                   matching_controls=same_controls,controls=len(turns_a),
                   matching_frames=sum(a==b for a,b in zip(frames_a,frames_b,strict=True)),frames=len(frames_a))
        if case == "ambiguous":
            second = after["rounds"][1]
            row["second_round_cues"] = second["cues"]
            row["second_round_clicks"] = second["accepted"]
            row["withheld"] = (len(second["cues"]) == 1 and not second["accepted"]
                               and after["last_unacknowledged"] is None)
        results[case] = row
    return results


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("previous",type=Path)
    parser.add_argument("current",type=Path)
    parser.add_argument("--write",action="store_true")
    args = parser.parse_args()
    results = measure(args.previous,args.current)
    target = HERE / "regression.json"
    if args.write:
        target.write_text(json.dumps(results,indent=2)+"\n")
    else:
        assert read(target)==results
    print({c:row["rounds"] for c,row in results.items()})
