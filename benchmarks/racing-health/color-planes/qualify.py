"""Apply the registered two-host release thresholds to the verified stock results."""
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def assess():
    ids = json.loads((HERE / "builds.json").read_bytes())
    results = json.loads((HERE / "results.json").read_bytes())
    checks = {}
    for host, run in results.items():
        suite = (HERE / (host + "-suite.txt")).read_text()
        assert re.search(r"Ran 382 tests in ", suite) and suite.rstrip().endswith("\nOK")
        old, new = run["fresh"]
        checks[host] = dict(
            cpu_at_least_eight_percent=run["timing"]["reduction_percent"] >= 8,
            score_and_updates=(new["displayed_peak"] >= old["displayed_peak"]
                               and new["decisions"] >= old["decisions"] and new["finishes"] <= old["finishes"]),
            clean=all(not any(row[k] for k in ("errors", "refused", "dropped")) for row in (old, new)))
    passed = all(all(row.values()) for row in checks.values())
    return dict(installed=ids["installed"], candidate=ids["candidate"], checks=checks,
                eligible_for_four_game_qualification=passed)


if __name__ == "__main__":
    print(json.dumps(assess(), indent=2))
