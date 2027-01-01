"""Estimate how much of a measured Linux practice gain transfers to warmed Kaggle play."""

import argparse
from collections import defaultdict
from fractions import Fraction
import json
from pathlib import Path
from statistics import mean


def gain(row, host):
    scores = row[host]
    values = [Fraction(scores[role]) for role in ("parent", "candidate")]
    if any(value < 0 or value > 1 for value in values):
        raise ValueError("Expected two capped per-game scores")
    return values[1] - values[0]


def title_average(rows, measure):
    by_title = defaultdict(list)
    for row in rows:
        by_title[row["game"]].append(measure(row))
    return mean(mean(values) for values in by_title.values())


def fitted_weight(rows):
    # Fit an interpolation between carrying the parent forward and trusting Linux.
    # Each title gets one vote even when a study has several seeds for that title.
    power = title_average(rows, lambda row: gain(row, "linux") ** 2)
    if not power:
        return Fraction(1)
    product = title_average(rows, lambda row: gain(row, "linux") * gain(row, "kaggle"))
    return min(Fraction(1), max(Fraction(0), product / power))


def compare(rows):
    titles = {row["game"] for row in rows}
    if len(titles) < 2:
        raise ValueError("At least two distinct training titles are required to evaluate transfer")
    folds = []
    for title in sorted(titles):
        other = [row for row in rows if row["game"] != title]
        weight = fitted_weight(other)
        radius = max(abs(gain(row, "kaggle") - gain(row, "linux")) for row in other)
        for row in rows:
            if row["game"] != title:
                continue
            local, hosted = gain(row, "linux"), gain(row, "kaggle")
            errors = {name: str(abs(hosted - estimate)) for name, estimate in
                      (("linux", local), ("carry_parent", Fraction(0)), ("fitted", local * weight))}
            folds.append(dict(game=title, seed=row["seed"], other_titles=sorted(titles - {title}),
                              fitted_weight=str(weight), linux_gain=str(local), kaggle_gain=str(hosted),
                              absolute_error=errors, other_titles_max_error=str(radius),
                              within_other_titles_max_error=abs(hosted - local) <= radius))
    methods = ("linux", "carry_parent", "fitted")
    errors = {k: title_average(folds, lambda row: Fraction(row["absolute_error"][k])) for k in methods}
    selected = min(methods, key=errors.get)
    weight = {"linux": Fraction(1), "carry_parent": Fraction(0), "fitted": fitted_weight(rows)}[selected]
    return dict(folds=folds, title_balanced_mae={k: str(v) for k, v in errors.items()},
                titles=len(titles), pairs=len(rows), selected=selected, selected_weight=str(weight),
                fitted_weight_all_titles=str(fitted_weight(rows)),
                historical_max_absolute_error=str(max(Fraction(f["absolute_error"][selected]) for f in folds)))


def evaluate(panel):
    training, stress, targets = (panel[k] for k in ("training", "cold_stress", "targets"))
    rows = training + stress + targets
    identities = [(row["game"], row["seed"]) for row in rows]
    if (len(set(identities)) != len(rows) or not targets
            or {r["game"] for r in training + stress} & {r["game"] for r in targets}
            or any(r["linux_model"] != "controlled_http" for r in training + targets)
            or any(r["linux_model"] != "cold" for r in stress)
            or any("kaggle" in r for r in targets)):
        raise ValueError("Invalid train/test split, duplicated board, or mismatched local model condition")
    comparison = compare(training)
    weight = Fraction(comparison["selected_weight"])
    radius = Fraction(comparison["historical_max_absolute_error"])
    stress_errors = []
    for row in stress:
        local, actual = gain(row, "linux"), gain(row, "kaggle")
        stress_errors.append(dict(game=row["game"], seed=row["seed"], linux_gain=str(local),
                                  kaggle_gain=str(actual), absolute_error=str(abs(local * weight - actual))))
    forecasts = []
    for row in targets:
        local = gain(row, "linux")
        estimate = local * weight
        forecasts.append(dict(game=row["game"], seed=row["seed"], seconds=row["seconds"],
                              linux_gain=str(local), estimated_gain=str(estimate),
                              historical_error_range=[str(max(-1, estimate - radius)), str(min(1, estimate + radius))]))
    return dict(controlled_http=comparison, cold_stress=stress_errors, forecasts=forecasts,
                scale="Difference in capped practice score, candidate minus parent, within each matched board.",
                range_rule="Estimate plus or minus the largest held-title error of the selected method, clipped "
                           "to the attainable difference. This is an empirical sensitivity range.")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("panel", type=Path)
    print(json.dumps(evaluate(json.loads(cli.parse_args().panel.read_bytes())), indent=2))
