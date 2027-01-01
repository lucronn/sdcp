"""Replay the real study and check that an altered target seed or scoring basis fails."""

from copy import deepcopy
import json
from pathlib import Path
import platform
import sys

study = Path(__file__).resolve().parents[1]
project = study.parents[2]
sys.path.insert(0, str(project / "experiments/kaggle_scoring/ranked_linux_panel"))
import routed_forecast as route


def rejected(fn, *args):
    try:
        fn(*args)
    except ValueError as err:
        return str(err)
    raise AssertionError("A mismatched calibration source was accepted")


def verify():
    eligible = route.forecast.read(route.freeze_title())
    broad = route.forecast.read(study / "payload/registration.json")
    parent = route.forecast.read(study / "payload/v5-kaggle-report.json")
    registry = route.forecast.read(study / "payload/referee/judge-registration.json")
    plan = route.forecast.read(route.WARM / "registration.json")
    audit = route.forecast.read(route.WARM / "hosted-audit.json")
    briefs = {role: route.forecast.read(route.REACH / filename) for role, filename in
              (("v5", "v5.json"), ("v8", "four_specialists.json"))}
    routes = route.eligible_games(broad, parent, briefs)
    expected = {k for k, v in routes.items() if v}
    assert expected == {"fair_mines", "echo_vault"}
    assert all(g["methods"][rule][route.TITLE] == g["methods"][rule][route.PARENT]
               for g in eligible["games"] if g["game"] not in expected for rule in route.forecast.RULES)
    for rule in route.forecast.RULES:
        assert eligible["means"][rule][route.PARENT] == parent["scenarios"][rule]["practice_bounds"]
    wrong_seed = deepcopy(parent)
    next(r for r in wrong_seed["per_game"] if r["game"] == "fair_mines")["seed"] = eligible["boards"]["fair_mines"][0]["seed"]
    altered_ref = deepcopy(plan)
    altered_ref["games"]["echo_vault"]["spec"]["scoring"]["reference"] = 8
    wrong_player = deepcopy(briefs)
    wrong_player["v8"]["notebook"] = broad["participants"]["v5"]
    return dict(system=platform.platform(), python=platform.python_version(),
                reproduced=route.forecast.digest(study / "route-forecasts/early.json"),
                cases=len(parent["per_game"]), distinct_changed_titles=sorted(expected), prior_bounds_exact=True,
                rejected=dict(reused_seed=rejected(route.donor_boards, wrong_seed, routes, registry, plan, audit),
                              altered_reference=rejected(route.donor_boards, parent, routes, registry, altered_ref, audit),
                              different_player=rejected(route.eligible_games, broad, parent, wrong_player)))


if __name__ == "__main__":
    print(json.dumps(verify(), indent=2))
