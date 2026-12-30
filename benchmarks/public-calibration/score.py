"""Score declared splits or estimate public performance from matched SDCP practice runs."""

import argparse
from datetime import datetime, timedelta
from pathlib import Path
import json
import math
from statistics import fmean
import sys

HERE = Path(__file__).resolve().parent
if sys.flags.isolated:
    sys.path.insert(0, str(HERE))

from measurements import compare, digest, measure, opening, read, summarize
from splits import score_splits, SPLIT_SIZE


def benchmarks_dir():
    if HERE.parent.name == "benchmarks":
        return HERE.parent
    return HERE.parents[2] / "sdcp-progress" / "benchmarks"


def verify_sources(anchors, *panels):
    """One practice file records a single notebook and duration, even across split reports."""
    aliases = {row["returned_notebook"]: row["notebook"] for row in anchors
               if "returned_notebook" in row}
    owners = {}
    for row in (*anchors, *panels):
        book = row["notebook"]
        identity = (aliases.get(book, book), row["seconds"])
        for source in row["source_sha256"]:
            if owners.setdefault(source, identity) != identity:
                raise ValueError("practice digest reused across notebooks or game durations")


def ranked_runs(root, history, rules):
    """Join submission records by ID. A team row shows the best score to date."""
    anchors = []
    used = set()
    for item in history:
        snapshot = read(root / item["snapshot"])
        release = read(root / item["release"])
        for record in (snapshot, release):
            if (record["competition"] != "generalist-gaming-agent"
                    or record["leaderboard"] != "public"):
                raise ValueError("expected a public GGA leaderboard snapshot")
        ref = item["ref"]
        entries = [entry for entry in snapshot["entries"] if entry["ref"] == ref]
        if len(entries) != 1 or entries[0]["status"] != "COMPLETE" or ref in used:
            raise ValueError(f"{ref}: missing, duplicate or unfinished submission")
        entry = entries[0]
        actual = entry["public_score"]
        if type(actual) not in (int, float) or not 0 <= actual <= 1:
            raise ValueError(f"{ref}: invalid public score")
        submitted = datetime.fromisoformat(entry["submitted_at_utc"])
        if submitted.utcoffset() != timedelta(0):
            raise ValueError(f"{ref}: expected a UTC submission date")
        book = digest(release["notebook_sha256"])
        if release.get("entries"):
            latest = max(release["entries"], key=lambda row: datetime.fromisoformat(row["submitted_at_utc"]))
            if latest != entry:
                raise ValueError(f"{ref}: release and submission disagree")
        elif release["team_submissions"] != 1 or release["score"] != actual:
            raise ValueError(f"{ref}: ambiguous single-entry release")

        sample = read(root / item["sample"])
        panel = opening(sample, item.get("side", "trial"))
        if item.get("side") == "installed":
            hosted = read(root / item["hosted"])
            if (hosted["status"] != "COMPLETE" or hosted["release_notebook"] != book
                    or sample["control_release"] != book or hosted["returned_sha256"] != panel["notebook"]):
                raise ValueError(f"{ref}: unverified returned notebook")
            panel["returned_notebook"] = panel["notebook"]
            panel["notebook"] = book
        if panel["notebook"] != book:
            raise ValueError(f"{ref}: sample and ranked notebook disagree")
        anchor = summarize(panel, rules)
        anchor.update(ref=ref, submitted_at_utc=submitted.isoformat(), public_score=actual)
        if "returned_notebook" in panel:
            anchor["returned_notebook"] = panel["returned_notebook"]
        anchors.append(anchor)
        used.add(ref)
    if not anchors:
        raise ValueError("no scored submissions")
    verify_sources(anchors)
    return sorted(anchors, key=lambda row: row["submitted_at_utc"])


def predict(candidate, anchors):
    comparisons = [compare(candidate, anchor) for anchor in anchors]
    base = fmean(anchor["public_score"] for anchor in anchors)
    paired = [pair["scenarios"]["sum_across_lives"]["if_other_results_held"]
              for pair in comparisons]
    adjusted = fmean(paired) if None not in paired else None
    return {"historical_mean": base, "if_opening_gains_persist": adjusted,
            "comparisons": comparisons}


def transfer_weight(checks):
    """Least-squares blend of baseline and one-sixteenth deltas on past forecasts."""
    checks = [row for row in checks if row["paired_prediction"] is not None]
    gains = [row["paired_prediction"] - row["baseline"] for row in checks]
    power = math.fsum(gain * gain for gain in gains)
    if power == 0:
        return None
    residuals = [row["actual"] - row["baseline"] for row in checks]
    slope = math.sumprod(gains, residuals) / power
    return min(1.0, max(0.0, slope))


def calibrated(forecast, weight):
    base = forecast["historical_mean"]
    if weight is None or forecast["if_opening_gains_persist"] is None:
        return base
    return base + weight * (forecast["if_opening_gains_persist"] - base)


def backtest(anchors):
    """Walk forward once. Never supply the target score or later scores to the estimator."""
    checks = []
    for index, target in enumerate(anchors):
        prior = anchors[:index]
        if not prior:
            continue
        forecast = predict(target, prior)
        weight = transfer_weight(checks)
        prediction = calibrated(forecast, weight)
        actual = target["public_score"]
        paired = forecast["if_opening_gains_persist"]
        checks.append({"ref": target["ref"], "trained_on": [row["ref"] for row in prior],
                       "actual": actual, "predicted": prediction, "opening_weight": weight,
                       "absolute_error": abs(actual - prediction),
                       "baseline": forecast["historical_mean"],
                       "baseline_absolute_error": abs(actual - forecast["historical_mean"]),
                       "paired_prediction": paired,
                       "paired_absolute_error": abs(actual - paired) if paired is not None else None})
    paired_errors = [row["paired_absolute_error"] for row in checks if row["paired_absolute_error"] is not None]
    return {"checks": checks,
            "mae": fmean(row["absolute_error"] for row in checks) if checks else None,
            "baseline_mae": fmean(row["baseline_absolute_error"] for row in checks) if checks else None,
            "paired_mae": fmean(paired_errors) if paired_errors else None}


def estimate(sample, anchors, rules, full=None):
    panel = opening(sample) if "comparison" in sample else sample
    candidate = summarize(panel, rules)
    if candidate["seconds"] != 30:
        raise ValueError("estimate uses 30 second openings. Supply ten-minute pairs via --full")
    full_runs = [summarize(item, rules) for item in full] if full else []
    verify_sources(anchors, candidate, *full_runs)
    # Retrospective estimates use only earlier submissions, even for an old notebook.
    for index, anchor in enumerate(anchors):
        if anchor["notebook"] == candidate["notebook"] or anchor.get("returned_notebook") == candidate["notebook"]:
            anchors = anchors[:index]
            break
    if not anchors:
        raise ValueError("no earlier calibration for this notebook")
    forecast = predict(candidate, anchors)
    validation = backtest(anchors)
    weight = transfer_weight(validation["checks"]) if forecast["if_opening_gains_persist"] is not None else None
    report = {
        "estimate": calibrated(forecast, weight),
        "method": "public mean plus fitted share of opening changes" if weight is not None else "historical public mean",
        "opening_weight": weight,
        "confidence": "low",
        "coverage": {"public_games": SPLIT_SIZE, "sample_games": 4,
                     "unobserved_public_games": SPLIT_SIZE - 4, "seconds_per_game": 30,
                     "competition_seconds": 600},
        "candidate": candidate, "observations": panel["games"], "rules": rules,
        "anchors": anchors, "opening_sensitivity": forecast, "forward_validation": validation,
        "limits": ["Opening gains may disappear before 600 seconds.",
                   "The twelve undisclosed public games have no local observations.",
                   "Past errors do not bound a new submission."],
    }
    if forecast["if_opening_gains_persist"] is None:
        report["limits"].append("Incompatible opening and public total. Using the historical mean.")
    elif weight is None:
        report["limits"].append("Past openings supply no variation to estimate transfer. Using the historical mean.")
    if full_runs:
        ranked, trial = full_runs
        matches = [a for a in anchors if a["notebook"] == ranked["notebook"]]
        if (len(matches) != 1 or candidate["notebook"] != trial["notebook"]
                or trial["seconds"] != 600):
            raise ValueError("full runs require matching ranked and candidate notebooks and seeds")
        for panel, short in ((ranked, matches[0]), (trial, candidate)):
            for key in ("seeds", "practice_date", "seed_salt"):
                if panel[key] != short[key]:
                    raise ValueError(f"unmatched full game {key} and opening")
        ranked.update(ref=matches[0]["ref"], public_score=matches[0]["public_score"])
        paired = compare(trial, ranked)
        report["full_game_check"] = {"ranked": ranked, "candidate": trial, "paired": paired}
        if not all(row["compatible_with_split"] for row in paired["scenarios"].values()):
            report["limits"].append("Local sample contributions exceed the ranked score or leave an impossible remainder.")
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--benchmarks", type=Path, default=benchmarks_dir())
    commands = parser.add_subparsers(dest="command", required=True)
    score = commands.add_parser("score", help="average one or both declared 16-game splits")
    score.add_argument("results", type=Path)
    score.add_argument("--membership", type=Path, help="JSON object mapping gateway game IDs to splits")
    panel = commands.add_parser("measure", help="compact a four-game practice run")
    panel.add_argument("files", nargs="+", type=Path, help="circuit or single-game practice.json files")
    forecast = commands.add_parser("estimate", help="calibrate a new 30-second sample.json")
    forecast.add_argument("sample", type=Path)
    forecast.add_argument("--history", type=Path, default=HERE / "history.json")
    forecast.add_argument("--full", type=Path, nargs=2, metavar=("RANKED", "CANDIDATE"),
                          help="two ten-minute reports produced by measure")
    args = parser.parse_args()
    try:
        if args.command == "score":
            report = score_splits(read(args.results), read(args.membership) if args.membership else None)
        else:
            rules = read(args.benchmarks / "practice-score-references/organizer.json")["scoring"]
            if args.command == "measure":
                report = measure(args.files, rules)
            else:
                anchors = ranked_runs(args.benchmarks, read(args.history), rules)
                full = [read(path) for path in args.full] if args.full else None
                report = estimate(read(args.sample), anchors, rules, full)
        print(json.dumps(report, indent=2, allow_nan=False, sort_keys=True))
    except (KeyError, ValueError, TypeError, OSError, AttributeError, OverflowError) as error:
        parser.error(f"invalid scoring input: {error}")


if __name__ == "__main__":
    main()
