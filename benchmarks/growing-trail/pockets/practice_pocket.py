"""Compare the fresh organizer circuits and apply the long-game and ordinary outcomes."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "long-games"))
from circuits import circuit, compare
from ordinary_outcomes import ordinary_measures


def practice(directory=HERE, controls=HERE):
    ids = json.loads((directory / "identity.json").read_bytes())
    reports = {}
    for host in ("mac", "linux"):
        games = {}
        moves = {}
        for role, book, mod in (
            ("control", ids["parent"], ids["parent_module"]),
            ("trial", ids["candidate"], ids["module"]),
        ):
            folder = controls if role == "control" else directory
            games[role], moves[role] = circuit(folder / f"{host}-{role}.tar.xz", book)
            assert (
                games[role]["served"]["growing_trail"] == mod
                and games[role]["served"]["agent"] == ids["agent"]
            )
        for field, first in games["control"]["games"].items():
            assert first["seed"] == games["trial"]["games"][field]["seed"]
        reports[host] = dict(
            **games, comparison=compare(moves["control"], moves["trial"])
        )
    return reports


def decide():
    ids = json.loads((HERE / "identity.json").read_bytes())
    short = json.loads((HERE / "screen.json").read_bytes())
    long = json.loads((HERE / "ten-minutes.json").read_bytes())
    ordinary = json.loads((HERE / "ordinary.json").read_bytes())
    checked, hosts = ordinary_measures(HERE, ids, ordinary)
    criteria = {"four_minute_screen": short["qualified_for_long_games"]}
    criteria.update(
        {"ten_minutes_" + k: v for k, v in long["registered_measures"].items()}
    )
    criteria.update(checked)
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("report", choices=("practice", "selection"))
    print(
        json.dumps(
            practice() if p.parse_args().report == "practice" else decide(), indent=2
        )
    )
