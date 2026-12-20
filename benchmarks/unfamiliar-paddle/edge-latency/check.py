"""Check the fresh game against its parent and reconcile optional stock-game receipts."""
import argparse
from hashlib import sha256
import json
import math
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
BASE = HERE.parent
sys.path.insert(0, str(BASE / "pointer"))
from measure import linux_digits, measure
from boards import digits
from check_external import contents
from check_circuits import circuit, compare

PARENT_RUNS = BASE / "pointer/acknowledged"


def relay(path):
    raw = contents(path)["turns.jsonl"].splitlines()
    ms = sorted(json.loads(line)["relay_ms"] for line in raw)
    return {"n": len(ms), "median_ms": median(ms), "p95_ms": ms[math.ceil(0.95*len(ms))-1]}


def mouse(host, trial_path):
    ids = json.loads((HERE / "identity.json").read_bytes())
    baseline = PARENT_RUNS / host / "trial-mouse.tar.xz"
    labels = linux_digits() if host == "linux" else digits()
    old, old_frames, old_actions = measure(baseline, "mouse", "baseline", labels, ids)
    new, frames, actions = measure(trial_path, "mouse", "trial", labels, ids)
    checks = {"seed": new["seed"] == old["seed"], "pictures": old_frames == frames and len(frames) == 596,
              "controls": old_actions == actions and len(actions) == 149 and new["tools"].get("move") == 5,
              "return": old["returns"] == new["returns"] == [20.6],
              "clear": old["clears"] == new["clears"] == [26.8],
              "lives": old["lost"] == new["lost"] == [],
              "inputs": all(new[k] == 0 for k in ("refused", "dropped", "replaced"))}
    return {"host": host, "parent": old["notebook"], "candidate": new["notebook"],
            "passed": all(checks.values()), "checks": checks, "tools": new["tools"],
            "turns": len(actions), "pictures": len(frames), "returns_s": new["returns"],
            "clears_s": new["clears"], "seed": new["seed"], "archive_sha256": sha256(trial_path.read_bytes()).hexdigest(),
            "relay": {"parent": relay(baseline), "candidate": relay(trial_path)}}


def stock(host, trial_path):
    ids = json.loads((HERE / "identity.json").read_bytes())
    old, old_actions = circuit(PARENT_RUNS / host / "stock.tar.xz", ids["parent"])
    new, actions = circuit(trial_path, ids["candidate"])
    details = compare(old_actions, actions)
    rows = {}
    for name, result in new["games"].items():
        a, b = old["games"][name], details[name]
        rows[name] = {"same_actions": b["same_move"], "same_pictures": b["same_picture"],
                      "seed": result["seed"], "outcome": result["outcome"], "turns": result["turns"],
                      "passed": (b["same_move"] == b["same_picture"] == result["turns"] == 149 and
                                 a["seed"] == result["seed"] and a["outcome"] == result["outcome"] and
                                 not any(result[k] for k in ("errors", "missed", "dropped", "refused")))}
    return {"host": host, "candidate": ids["candidate"], "parent": ids["parent"],
            "passed": all(r["passed"] for r in rows.values()), "games": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("test", choices=("mouse", "stock"))
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    report = (mouse if args.test == "mouse" else stock)(args.host, args.archive)
    print(json.dumps(report, indent=2))
    sys.exit(0 if report["passed"] else 1)
