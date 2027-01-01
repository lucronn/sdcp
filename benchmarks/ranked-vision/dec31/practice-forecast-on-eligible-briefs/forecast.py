"""Compare direct Linux scores with a paired correction from the previous numbered Kaggle player."""

import argparse
from datetime import datetime, timezone
from hashlib import file_digest
import json
import math
from pathlib import Path
from tempfile import NamedTemporaryFile


RULES = ("highest_single_balance", "sum_across_lives")
CONDITIONS = ("registration_sha256", "judge_sha256", "camera_source_sha256", "practice_runner_sha256",
              "organizer_commit", "requested_game_seconds", "practice_date", "seed_salt")


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def seal(path, value):
    if not path.exists():
        with NamedTemporaryFile(dir=path.parent, delete=False) as stream:
            stream.write((json.dumps(value, indent=2, allow_nan=False) + "\n").encode())
        tmp = Path(stream.name)
        try:
            path.hardlink_to(tmp)
        except FileExistsError:
            pass
        finally:
            tmp.unlink()
    if read(path) != value:
        raise ValueError(f"An existing result differs from the reproduced measurement at {path}")


def reading(row, rule):
    item = row["readings"][rule if row["game"] == "asteroid_capitalist" else "observed"]
    value = item["normalized"]
    if value is None:
        return dict(recorded=None, bounds=[0.0, 1.0])
    if not math.isfinite(value) or not 0 <= value <= 1:
        raise ValueError("Expected a finite organizer-normalized score")
    return dict(recorded=value, bounds=[value, 1.0 if item["lower_bound"] else value])


def adjusted(previous, parent, child):
    def clip(value):
        return min(1.0, max(0.0, value))

    reported = [r["recorded"] for r in (previous, parent, child)]
    point = None if None in reported else clip(reported[0] + (reported[2] - reported[1]))
    return dict(recorded=point, bounds=[
        clip(previous["bounds"][0] + (child["bounds"][0] - parent["bounds"][1])),
        clip(previous["bounds"][1] + (child["bounds"][1] - parent["bounds"][0]))])


def register_rows(*panels):
    reference = panels[0]
    for panel in panels:
        if any(panel[k] != reference[k] for k in CONDITIONS) or len(panel["per_game"]) != 16:
            raise ValueError("The registered sixteen-game schedule or source differs")
    for rows in zip(*(p["per_game"] for p in panels), strict=True):
        game = rows[0]["game"]
        if any(r[k] != rows[0][k] for r in rows for k in ("game", "group", "seed", "scoring")):
            raise ValueError(f"Different game conditions on {game}")
        if any(r["status"] != "ok" or r["game_seconds"] != reference["requested_game_seconds"]
               or r["render"].get("wall_capped_s") is not None for r in rows):
            raise ValueError(f"Incomplete clock or organizer run on {game}")
        yield rows


def linux_report(root, role, registration, player):
    lane = root / role / "measured"
    audit, report, profile = (read(lane / name) for name in ("audit.json", "judge.json", "linux-profile.json"))
    if (report["notebook_sha256"] != player or audit["notebook_sha256"] != player
            or audit["report_sha256"] != digest(lane / "judge.json") or audit["games"] != 16
            or profile["registration"] != registration or profile["arm"] != role
            or profile["notebook_sha256"] != player or profile["model"]["transport"] != "controlled_http"
            or profile["model"] != read(lane / "model.json") or not report["platform"].startswith("Linux-")):
        raise ValueError(f"The {role} source, judge audit or endpoint profile differs")
    return report


def prediction(payload, runs, plan):
    registered = digest(payload / "registration.json")
    prior = read(payload / "v5-kaggle-report.json")
    if (prior["notebook_sha256"] != plan["participants"]["v5"]
            or digest(payload / "v5-kaggle-report.json") != plan["files"]["v5-kaggle-report.json"]):
        raise ValueError("The earlier Kaggle scores belong to a different player")
    parent, candidate = (linux_report(runs, role, registered, plan["participants"][role]) for role in ("v5", "v8"))
    games = []
    for before, first, second in register_rows(prior, parent, candidate):
        item = dict(game=before["game"], group=before["group"], seed=before["seed"], methods={})
        for rule in RULES:
            old, a, b = (reading(row, rule) for row in (before, first, second))
            item["methods"][rule] = dict(linux=b, previous_kaggle=old, previous_kaggle_plus_linux_change=adjusted(old, a, b))
        games.append(item)
    return dict(registration=registered, v5_reference=plan["v5_reference"], participants=plan["participants"],
                linux_audits={role: digest(runs / role / "measured/audit.json") for role in ("v5", "v8")},
                games=games)


def evaluate(predictions, actual, prior, plan):
    models = plan["models"]
    saved = {g["game"]: g for g in predictions["games"]}
    outcomes = {}
    for rule in RULES:
        details, errors = [], {model: [] for model in models}
        for _, row in register_rows(prior, actual):
            g = saved[row["game"]]
            if (row["seed"], row["group"]) != (g["seed"], g["group"]):
                raise ValueError("The forecast belongs to another seed or title")
            seen, estimates = reading(row, rule), g["methods"][rule]
            all_values = [seen, *estimates.values()]
            identified = all(v["recorded"] is not None and v["bounds"][0] == v["bounds"][1] for v in all_values)
            if identified:
                for model in models:
                    errors[model].append(abs(estimates[model]["recorded"] - seen["recorded"]))
            details.append(dict(game=row["game"], observed=seen, estimates=estimates, included_in_mae=identified))
        outcomes[rule] = dict(games=details, exact_games=len(errors[models[0]]), total_games=len(details),
                              mean_absolute_error={m: math.fsum(e) / len(e) if e else None for m, e in errors.items()})
    return outcomes


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("payload", type=Path)
    cli.add_argument("runs", type=Path)
    cli.add_argument("forecast", type=Path)
    cli.add_argument("--settle", type=Path, metavar="KAGGLE_CASE")
    args = cli.parse_args()
    plan = read(args.payload / "registration.json")
    results = prediction(args.payload, args.runs, plan)
    if args.settle and not args.forecast.is_file():
        cli.error("A previously sealed forecast is required for settlement")
    sealed_at = (read(args.forecast)["sealed_utc"] if args.forecast.is_file()
                 else datetime.now(timezone.utc).isoformat())
    seal(args.forecast, dict(sealed_utc=sealed_at, **results))
    if args.settle:
        folder = args.settle
        req = read(folder / "private-request.json")
        verified = read(folder / "hosted/verification.json")
        report = folder / "hosted/panel/judge.json"
        audit = read(folder / "hosted/panel/audit.json")
        actual = read(report)
        tag = f"{req['kernel']}/{req['version']}"
        if (req["kernel"] != plan["v8_reference_kernel"] or verified["kernel"] != tag
                or verified["status"] != "COMPLETE" or verified["participant_sha256"] != plan["participants"]["v8"]
                or actual["notebook_sha256"] != plan["participants"]["v8"] or audit["games"] != 16
                or verified["uploaded_notebook_sha256"] != req["notebook_sha256"]
                or digest(report) != audit["report_sha256"] or digest(report) != verified["report_sha256"]
                or verified["gpu_gameplay"]["successful_model_calls_during_panel"] < 1):
            raise ValueError("Expected the independently graded offline Kaggle v8 panel")
        outcome = evaluate(results, actual, read(args.payload / "v5-kaggle-report.json"), plan)
        completed = datetime.fromisoformat(actual["finished_utc"])
        seal(args.forecast.with_name("settlement.json"), dict(
            kernel=tag, forecast=digest(args.forecast), actual_report=digest(report),
            frozen_before_completed_gameplay=datetime.fromisoformat(sealed_at) < completed, results=outcome))
    print(args.forecast)


if __name__ == "__main__":
    main()
