"""Reconcile the first four ordinary games and any registered repeats on Mac and Linux."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
TRAIL = HERE.parents[1] / "growing-trail"
PREVIOUS = TRAIL / "vacated"
sys.path.insert(0, str(TRAIL / "long-games"))
from circuits import circuit, compare
from ordinary_outcomes import ordinary_measures
from check_selection import check


def ordinary():
    ids = json.loads((HERE / "identity.json").read_bytes())
    old_ids = json.loads((PREVIOUS / "identity.json").read_bytes())
    assert (
        old_ids["candidate"] == ids["parent"]
        and old_ids["agent"] == ids["parent_agent"]
    )
    hosts = {}
    for host in ("mac", "linux"):
        old, before = circuit(PREVIOUS / f"{host}-trial.tar.xz", ids["parent"])
        new, after = circuit(HERE / f"{host}-trial.tar.xz", ids["candidate"])
        assert (
            old["served"].get("falling_blocks") is None
            and new["served"]["falling_blocks"] == ids["module"]
        )
        assert (
            old["served"]["agent"] == ids["parent_agent"]
            and new["served"]["agent"] == ids["agent"]
        )
        assert (
            old["served"]["growing_trail"]
            == new["served"]["growing_trail"]
            == old_ids["module"]
        )
        assert old["served"]["paddle"] == new["served"]["paddle"]
        assert all(
            new["games"][name]["seed"] == data["seed"]
            for name, data in old["games"].items()
        )
        hosts[host] = dict(control=old, trial=new, comparison=compare(before, after))
    return hosts


def decision():
    ids = json.loads((HERE / "identity.json").read_bytes())
    play = json.loads((HERE / "games.json").read_bytes())
    assert all(play["criteria"].values()) and play["gameplay_screen_passed"]
    initial = json.loads((HERE / "ordinary.json").read_bytes())
    checks, hosts = ordinary_measures(HERE, ids, initial)
    criteria = dict(play["criteria"], **checks)
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", choices=("ordinary", "decision", "installed"))
    name = cli.parse_args().report
    if name == "ordinary":
        result = ordinary()
    elif name == "decision":
        result = decision()
    else:
        selected = json.loads((HERE / "qualification.json").read_bytes())[
            "selection_supported"
        ]
        result = check(
            HERE,
            PREVIOUS,
            module_name="falling_blocks" if selected else "growing_trail",
        )
    print(json.dumps(result, indent=2))
