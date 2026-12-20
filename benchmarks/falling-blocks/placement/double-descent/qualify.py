"""Decide whether to select the confirmed-tap candidate after the registered trials."""

import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
PADDLE = HERE.parents[2] / "unfamiliar-paddle"
sys.path.insert(0, str(PADDLE))
from check_circuits import circuit, compare
from check_external import contents


def read(path):
    return json.loads(path.read_bytes())


def decision(version="confirmed"):
    folder = HERE / version
    ids = read(folder / "identity.json")
    game = read(HERE / (version + ".json"))
    criteria = dict(game["criteria"])
    hosts = {}
    for host in ("mac", "linux"):
        suite = (folder / (host + "-suite.txt")).read_text()
        tests = int(re.search(r"Ran (\d+) tests? in", suite).group(1))
        criteria[host + "_project_suite"] = tests >= (
            380 if version == "reacquire" else 377
        ) and suite.rstrip().endswith("\nOK")
        host_result = dict(tests=tests)
        trial_archive = folder / (host + "-stock.tar.xz")
        if trial_archive.exists():
            a, old = circuit(
                PADDLE / "edge-latency" / host / "stock.tar.xz", ids["parent"]
            )
            b, new = circuit(trial_archive, ids["candidate"])
            official = json.loads(contents(trial_archive)["gga_run_details.json"])
            cadence = {
                row["game_id"]: row["cadence_stats"]
                for row in official["per_game_results"]
            }
            details = compare(old, new)
            checks = {}
            for name, g in b["games"].items():
                previous = a["games"][name]
                d = details[name]
                checks[name] = (
                    d["same_picture"]
                    == d["same_move"]
                    == d["common"]
                    == g["turns"]
                    == 149
                    and previous["seed"] == g["seed"]
                    and previous["outcome"] == g["outcome"]
                    and previous["organizer_score"] == g["organizer_score"]
                    and cadence[name]["replaced"] == 0
                    and all(
                        not g[k] for k in ("errors", "refused", "dropped", "missed")
                    )
                )
            host_result.update(
                all_game_turns=[a["turns"], b["turns"]], stock_games=checks
            )
            criteria[host + "_ordinary_games"] = all(checks.values())
        else:
            assert not game["gameplay_passed"]
            host_result["stock_games"] = (
                "Gameplay threshold failed before stock qualification."
            )
        hosts[host] = host_result
    return dict(
        parent=ids["parent"],
        candidate=ids["candidate"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    print(
        json.dumps(
            decision(sys.argv[1] if len(sys.argv) > 1 else "confirmed"), indent=2
        )
    )
