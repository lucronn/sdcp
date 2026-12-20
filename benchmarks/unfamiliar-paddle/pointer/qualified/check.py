"""Compare the stricter notebook with the installed release on external and stock practice games."""
from pathlib import Path
import json
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from measure import compare as external
from check_circuits import circuit, compare as game_actions
from check_external import contents


def check(host, folder, baseline_folder, stock_baseline):
    ids = json.loads((HERE / "identity.json").read_bytes())
    courts = external(folder, ("mouse", "a", "b"), HERE / "identity.json", baseline_folder, host)
    for name, pair in courts.items():
        old, new = pair["baseline"], pair["trial"]
        aligned = pair["same_opening"] and pair["same_seed"]
        complete = all(not any(row[k] for k in ("missing_turns", "refused", "dropped", "replaced"))
                       and row["pictures"] == 596 for row in (old, new))
        if name == "mouse":
            passed = (len(new["returns"]) >= 1 and len(new["clears"]) >= 1
                      and len(new["lost"]) < len(old["lost"])
                      and new["lives_read"] == old["lives_read"] == 596)
        else:
            passed = pair["identical_images"] and pair["identical_moves"]
        pair["passed"] = bool(aligned and complete and passed)
    recorded, old_actions = circuit(stock_baseline, ids["parent"])
    latest, new_actions = circuit(folder / "stock.tar.xz", ids["candidate"])
    counts = game_actions(old_actions, new_actions)
    results = {}
    raw = json.loads(contents(folder / "stock.tar.xz")["gga_run_details.json"])["per_game_results"]
    for entry in raw:
        game = entry["game_id"]
        old, new = recorded["games"][game], latest["games"][game]
        cadence = entry["cadence_stats"]
        complete = (entry["status"] == "ok" and new["turns"] == 149 and
                    not any((cadence["refused"], cadence["dropped"], new["errors"], new["missed"])))
        outcome_match = old["outcome"] == new["outcome"]
        results[game] = dict(baseline=old["outcome"], candidate=new["outcome"], controls=counts[game],
                             turns=new["turns"], refused=cadence["refused"], dropped=cadence["dropped"],
                             passed=bool(complete and outcome_match and old["seed"] == new["seed"]))
    return dict(host=host, baseline=ids["parent"], candidate=ids["candidate"], external=courts,
                stock=results, passed=all(p["passed"] for p in [*courts.values(), *results.values()]))


if __name__ == "__main__":
    host, *paths = sys.argv[1:]
    print(json.dumps(check(host, *map(Path, paths)), indent=2))
