"""Compare the two native public circuits with their selected controls and test repeats."""

import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
sys.path.insert(0, str(BENCHMARKS / "growing-trail/long-games"))
from circuits import circuit, compare
from check_selection import check as check_selection
from ordinary_outcomes import ordinary_measures

CONTROLS = BENCHMARKS / "growing-trail/vacated"


def qualification_ids():
    build = json.loads((HERE / "identity.json").read_bytes())
    older = json.loads((HERE.parent / "identity.json").read_bytes())
    assert build["previous"] == older["candidate"]
    assert build["previous_module"] == older["module"]
    return dict(
        candidate=build["candidate"],
        parent=older["parent"],
        module=build["candidate_module"],
        agent=build["agent"],
        parent_agent=older["parent_agent"],
        builder_before=older["builder_before"],
        builder_after=older["builder_after"],
    )


def ordinary():
    ids = qualification_ids()
    hosts = {}
    for host in ("mac", "linux"):
        control, before = circuit(CONTROLS / f"{host}-trial.tar.xz", ids["parent"])
        trial, after = circuit(HERE / f"{host}-trial.tar.xz", ids["candidate"])
        assert control["served"].get("falling_blocks") is None
        assert control["served"]["agent"] == ids["parent_agent"]
        assert trial["served"]["agent"] == ids["agent"]
        assert trial["served"]["falling_blocks"] == ids["module"]
        for module in ("growing_trail", "paddle"):
            assert control["served"][module] == trial["served"][module]
        assert (
            list(control["games"])
            == list(trial["games"])
            == [
                "off_line",
                "blarglike",
                "cavebots",
                "asteroid_capitalist",
            ]
        )
        assert all(
            g["seed"] == control["games"][n]["seed"] for n, g in trial["games"].items()
        )
        hosts[host] = dict(
            control=control, trial=trial, comparison=compare(before, after)
        )
    return hosts


def decision():
    games = json.loads((HERE / "results.json").read_bytes())
    assert games["gameplay_passed"] and all(games["criteria"].values())
    ids = qualification_ids()
    checks, hosts = ordinary_measures(HERE, ids, ordinary())
    criteria = games["criteria"] | checks
    return dict(
        candidate=ids["candidate"],
        parent=ids["parent"],
        criteria=criteria,
        selection_supported=all(criteria.values()),
        hosts=hosts,
    )


def installed():
    selected = json.loads((HERE / "qualification.json").read_bytes())[
        "selection_supported"
    ]
    return check_selection(
        HERE,
        CONTROLS,
        module_name="falling_blocks" if selected else "growing_trail",
        identity_file="release-identity.json",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "report", choices=("ordinary", "decision", "identities", "installed")
    )
    report = parser.parse_args().report
    readers = {
        "ordinary": ordinary,
        "decision": decision,
        "identities": qualification_ids,
        "installed": installed,
    }
    print(json.dumps(readers[report](), indent=2))
