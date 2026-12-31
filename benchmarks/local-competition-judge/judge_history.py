"""Check practice estimates against dated, notebook-matched public scores."""

import argparse
from datetime import datetime, timedelta, timezone
import math
from pathlib import Path
from statistics import fmean

from judge_schedule import HERE, digest, read, save
from local_judge import aggregate
from score import benchmarks_dir, ranked_runs


def instant(value):
    result = datetime.fromisoformat(value)
    if result.utcoffset() != timedelta(0):
        raise ValueError("Expected an explicit UTC date")
    return result


def official(history, benchmarks, account, additional=()):
    if account["competition"] != "generalist-gaming-agent" or account["owner"] != "lucron":
        raise ValueError("Expected the owner's competition results")
    rules = read(benchmarks / "practice-score-references/organizer.json")["scoring"]
    legacy = ranked_runs(benchmarks, history, rules)
    releases = {item["ref"]: read(benchmarks / item["release"]) for item in history}
    rows = [dict(ref=r["ref"], notebook=r["notebook"], family="SDCP contest", public_score=r["public_score"],
                 submitted=r["submitted_at_utc"], known=releases[r["ref"]]["snapshot_utc"])
            for r in legacy]
    gpu = read(benchmarks / "ranked-vision/gpu-save.json")
    v2 = read(benchmarks / "ranked-vision/ranked-v2.json")
    if (gpu["uploaded_notebook_sha256"], gpu["kernel"], gpu["version"]) != (
            v2["notebook_sha256"], v2["kernel"], v2["version"]):
        raise ValueError("Ranked Vision v2's GPU and submission receipts differ")
    for entry in (v2, *additional):
        if entry["status"] != "COMPLETE" or entry["competition"] != account["competition"]:
            raise ValueError("A ranked anchor needs a terminal score from this competition")
        rows.append(dict(ref=entry["ref"], notebook=entry["notebook_sha256"], family=entry["kernel"],
                         public_score=float(entry["public_score"]), submitted=entry["submitted_at_utc"],
                         known=(entry.get("first_terminal_observed_at_utc") or entry.get("terminal_observed_at_utc")
                                or entry["checked_at_utc"])))
    checked = sorted(rows, key=lambda row: instant(row["submitted"]))
    listed = {r["ref"]: r for r in account["rows"] if r["status"] == "COMPLETE"}
    if (len(listed) != sum(r["status"] == "COMPLETE" for r in account["rows"])
            or len({r["ref"] for r in checked}) != len(checked) or listed.keys() != {r["ref"] for r in checked}):
        raise ValueError("Every completed account entry needs its own matched release receipt")
    for row in checked:
        entry = listed[row["ref"]]
        if (len(row["notebook"]) != 64 or row["notebook"][:12] not in entry["description"]
                or instant(entry["submitted_at_utc"]) != instant(row["submitted"])
                or not instant(row["submitted"]) <= instant(row["known"]) <= instant(account["verified_at"])
                or not 0 <= row["public_score"] == float(entry["public_score"]) <= 1):
            raise ValueError(f"{row['ref']}: ranked identity, chronology or score disagrees with the account")
    return checked


def measured(path, registration_hash):
    report = read(path)
    if report["scope"] != "practice" or report["registration_sha256"] != registration_hash:
        raise ValueError("Practice reports must use the same registered judge")
    outcomes = report["per_game"]
    values = {s: aggregate(outcomes, s) for s in ("highest_single_balance", "sum_across_lives")}
    if values != report["scenarios"]:
        raise ValueError("The stored practice bounds differ from the recorded game readings")
    complete = (report["requested_game_seconds"] == 600 and all(
        game["status"] == "ok" and game["game_seconds"] == 600 and not game["render"]["wall_capped_s"]
        and not game["agent_error"] and not game["agent_errors"] and game["recorded_decisions"] == game["steps"]
        and game["confirmed_input_receipts"] == game["possible_followups"]
        and not game["refused"] and not game["dropped"] and not game["render"]["input_timeouts"]
        for game in outcomes) and all(value["practice_observation"] is not None for value in values.values()))
    return dict(notebook=report["notebook_sha256"], finished=report["finished_utc"], complete=complete,
                registration_sha256=registration_hash, report_sha256=digest(path), platform=report["platform"],
                practice_date=report["practice_date"], seed_salt=report["seed_salt"], seconds=report["requested_game_seconds"],
                practice_bounds=[min(v["practice_bounds"][0] for v in values.values()),
                                 max(v["practice_bounds"][1] for v in values.values())],
                scenarios=values)


def compare_history(results, panels):
    """Measure practice discrepancies for the same notebook, including later reconstructions."""
    notebooks = {r["notebook"] for r in results}
    seen = set()
    for panel in panels:
        if panel["notebook"] not in notebooks or panel["seconds"] != 600:
            raise ValueError("A historical comparison needs a full-duration panel for a ranked notebook")
        if panel["report_sha256"] in seen:
            raise ValueError("A historical panel was supplied more than once")
        seen.add(panel["report_sha256"])
    rows = []
    for result in results:
        matched = []
        for panel in panels:
            if panel["notebook"] != result["notebook"]:
                continue
            score = result["public_score"]
            scenarios = {}
            for name, scenario in panel["scenarios"].items():
                lo, hi = scenario["practice_bounds"]
                public_lo, public_hi = scenario["components"]["published"]["practice_bounds"]
                weight = scenario["components"]["substitute"]["members"] / 16
                implied = [score - public_hi, score - public_lo]
                scenarios[name] = dict(
                    practice=scenario,
                    practice_minus_displayed_ranked=[lo - score, hi - score],
                    hidden_weight_if_published_scores_transfer=implied,
                    compatible_with_hidden_weight=(implied[0] <= weight and implied[1] >= 0),
                )
            matched.append(dict(report_sha256=panel["report_sha256"], finished_utc=panel["finished"],
                                complete=panel["complete"], platform=panel["platform"],
                                available_before_submission=instant(panel["finished"]) < instant(result["submitted"]),
                                scenarios=scenarios))
        rows.append(dict(**result, panels=matched))
    return dict(official_entries=len(results), matched_entries=sum(bool(r["panels"]) for r in rows),
                unmatched_refs=[r["ref"] for r in rows if not r["panels"]], rows=rows)


def forecast(family, notebook, cutoff, results, panels):
    prior = [r for r in results if instant(r["known"]) < cutoff and r["notebook"] != notebook]
    if not prior:
        return None
    relatives = [r for r in prior if r["family"] == family]
    candidate_panels = [p for p in panels if p["notebook"] == notebook and p["complete"] and instant(p["finished"]) < cutoff]
    candidate = max(candidate_panels, key=lambda p: instant(p["finished"]), default=None)
    anchors = []
    if candidate:
        fields = ("platform", "seed_salt", "practice_date", "registration_sha256", "seconds")
        for row in relatives:
            matched = [p for p in panels if p["notebook"] == row["notebook"] and p["complete"]
                       and instant(p["finished"]) < cutoff and all(p[k] == candidate[k] for k in fields)]
            if matched and row["notebook"] not in {a["notebook"] for a in anchors}:
                panel = max(matched, key=lambda p: instant(p["finished"]))
                anchors.append(dict(ref=row["ref"], notebook=row["notebook"], public_score=row["public_score"],
                                    practice_bounds=panel["practice_bounds"], report_sha256=panel["report_sha256"]))
    # These are conditional practice deltas, separate from errors actually observed on held-out submissions.
    delta = None
    if candidate and len(anchors) >= 2 and len({tuple(a["practice_bounds"]) for a in anchors}) >= 2:
        lo, hi = candidate["practice_bounds"]
        delta = [max(0.0, min(1.0, fmean(a["public_score"] + x - a["practice_bounds"][j] for a in anchors)))
                 for x, j in ((lo, 1), (hi, 0))]
    return dict(prior_refs=[r["ref"] for r in prior], family_refs=[r["ref"] for r in relatives],
                historical_mean=fmean(r["public_score"] for r in prior),
                last_public_score=prior[-1]["public_score"],
                family_baseline=relatives[-1]["public_score"] if relatives else None,
                candidate_panel=candidate, paired_anchors=anchors, conditional_average_offset_bounds=delta)


def backtest(results, panels):
    checks = []
    for row in results:
        predicted = forecast(row["family"], row["notebook"], instant(row["submitted"]), results, panels)
        if predicted is None:
            continue
        errors = {key: (None if predicted[key] is None else abs(predicted[key] - row["public_score"]))
                  for key in ("historical_mean", "last_public_score", "family_baseline")}
        checks.append(dict(ref=row["ref"], actual=row["public_score"], forecast=predicted, absolute_error=errors))
    statistics = {}
    for key in ("historical_mean", "last_public_score", "family_baseline"):
        errors = [c["absolute_error"][key] for c in checks if c["absolute_error"][key] is not None]
        statistics[key] = dict(held_out=len(errors), mae=fmean(errors) if errors else None,
                               largest_absolute_error=max(errors, default=None))
    return dict(checks=checks, error=statistics)


def settlement(prediction, receipt):
    if (receipt["status"] != "COMPLETE" or receipt["competition"] != prediction["competition"]
            or receipt["kernel"] != prediction["family"] or receipt["version"] != prediction["version"]
            or receipt["notebook_sha256"] != prediction["candidate_sha256"]
            or instant(prediction["created_utc"]) >= instant(receipt["submitted_at_utc"])):
        raise ValueError("The official result must follow and identify the forecasted numbered notebook")
    observed = float(receipt["public_score"])
    if not 0 <= observed <= 1:
        raise ValueError("Expected a finite public score between zero and one")
    predicted = prediction["prospective"]
    return dict(ref=receipt["ref"], candidate_sha256=receipt["notebook_sha256"], public_score=observed,
                forecasted_utc=prediction["created_utc"], submitted_utc=receipt["submitted_at_utc"],
                absolute_errors={k: None if predicted[k] is None else abs(predicted[k] - observed)
                                 for k in ("historical_mean", "last_public_score", "family_baseline")})


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    commands = cli.add_subparsers(dest="command", required=True)
    predict = commands.add_parser("forecast")
    predict.add_argument("account", type=Path)
    predict.add_argument("selection", type=Path)
    predict.add_argument("output", type=Path)
    compare = commands.add_parser("compare")
    compare.add_argument("account", type=Path)
    compare.add_argument("output", type=Path)
    for command in (predict, compare):
        command.add_argument("--panel", type=Path, action="append", default=[])
        command.add_argument("--additional-terminal", type=Path, action="append", default=[])
        command.add_argument("--registration", type=Path, default=HERE / "judge-registration.json")
        command.add_argument("--history", type=Path, default=HERE / "history.json")
        command.add_argument("--benchmarks", type=Path, default=benchmarks_dir())
    settle = commands.add_parser("settle")
    for field in ("forecast", "receipt", "output"):
        settle.add_argument(field, type=Path)
    args = cli.parse_args()
    if args.command == "settle":
        save(args.output, settlement(read(args.forecast), read(args.receipt)))
        return
    account = read(args.account)
    results = official(read(args.history), args.benchmarks, account, [read(path) for path in args.additional_terminal])
    registration_hash = digest(args.registration)
    panels = [measured(p, registration_hash) for p in args.panel]
    now = datetime.now(timezone.utc)
    if instant(account["verified_at"]) > now or any(instant(p["finished"]) > now for p in panels):
        raise ValueError("Evidence timestamps cannot be in the future")
    if args.command == "compare":
        save(args.output, dict(created_utc=now.isoformat(), competition=account["competition"],
                               registration_sha256=registration_hash, account_sha256=digest(args.account),
                               **compare_history(results, panels)))
        return
    selection = read(args.selection)
    root = Path(selection["build"]) / "private"
    metadata = read(root / "kernel-metadata.json")
    notebook = digest(root / metadata["code_file"])
    gpu = read(Path(selection["gpu_receipt"]))
    if (notebook != selection["notebook_sha256"] or notebook != gpu["uploaded_notebook_sha256"]
            or metadata["id"] != selection["kernel"] or selection["kernel"] != gpu["kernel"]
            or selection["version"] != gpu["version"] or selection["competition"] != account["competition"]):
        raise ValueError("Candidate and qualified numbered GPU source differ")
    if any(notebook[:12] in row["description"] for row in account["rows"]):
        raise ValueError("A prospective forecast needs a notebook that has not been submitted")
    report = dict(created_utc=now.isoformat(), competition=account["competition"], family=selection["kernel"],
                  version=selection["version"], candidate_sha256=notebook, account_sha256=digest(args.account),
                  registration_sha256=registration_hash, history=results, panels=panels,
                  chronological_backtest=backtest(results, panels),
                  prospective=forecast(selection["kernel"], notebook, now, results, panels))
    save(args.output, report)


if __name__ == "__main__":
    main()
