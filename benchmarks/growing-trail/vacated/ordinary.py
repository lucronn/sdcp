"""Reconcile the four ordinary games on both hosts and decide whether to select the trial."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
POCKETS = HERE.parent / "pockets"
sys.path.insert(0, str(POCKETS))
from practice_pocket import practice, ordinary_measures


def decide():
    ids = json.loads((HERE / "identity.json").read_bytes())
    long_games = json.loads((HERE / "games.json").read_bytes())
    assert long_games["eligible_for_ordinary_qualification"] == all(
        long_games["criteria"].values()
    )
    first = json.loads((HERE / "ordinary.json").read_bytes())
    measures, hosts = ordinary_measures(HERE, ids, first)
    criteria = dict(long_games["criteria"], **measures)
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", choices=("practice", "selection"))
    report = (
        practice(HERE, POCKETS)
        if parser.parse_args().report == "practice"
        else decide()
    )
    print(json.dumps(report, indent=2))
