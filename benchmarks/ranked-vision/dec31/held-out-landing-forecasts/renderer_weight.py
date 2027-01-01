"""Fit a Mac/Linux raw-score blend on completed CPU games and test it on a new title."""

import argparse
from collections import defaultdict
from datetime import datetime, timezone
from fractions import Fraction
from hashlib import sha256
import json
from pathlib import Path
from statistics import mean


ROOT = Path(__file__).resolve().parents[2]
HISTORY = ROOT.parent / "sdcp-progress/benchmarks/ranked-vision/dec31"
LANDING = ROOT / ".state/kaggle-camera-policies-20261231/inset-landing/kaggle-cpu"
OUT = ROOT / ".state/kaggle-local-judge-20261231/renderer-weight"
SOURCES = ("local-model-order/episodes.json", "falling-blocks-forecast/results.json",
           "moving-target-forecast/three-host-results.json")


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    return sha256(path.read_bytes()).hexdigest()


def save(path, value):
    encoded = (json.dumps(value, indent=2, allow_nan=False) + "\n").encode()
    if path.exists():
        if path.read_bytes() != encoded:
            raise ValueError(f"The frozen record differs at {path}")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as handle:
        handle.write(encoded)


def prior_scores():
    panels = defaultdict(list)
    matched = defaultdict(dict)
    for row in read(HISTORY / SOURCES[0])["episodes"]:
        key = tuple(row[f] for f in ("registration", "game", "seed", "seconds", "arm", "source"))
        hosts = matched[key]
        if row["host"] in hosts:
            raise ValueError(f"Duplicate renderer score in {key}")
        hosts[row["host"]] = row["raw"]
    for key, hosts in matched.items():
        panels[key[1]].append(hosts)
    for board in read(HISTORY / SOURCES[1])["games"].values():
        for arm, actual in board["kaggle_cpu"].items():
            panels["falling_blocks"].append({"kaggle_cpu": actual, **{
                host: data["scores"][arm] for host, data in board["forecasts"].items()}})
    for board in read(HISTORY / SOURCES[2])["conditions"].values():
        scores = board["raw_scores"]
        for arm in scores["kaggle_cpu"]:
            panels["moth_watch"].append({host: values[arm] for host, values in scores.items()})
    if "bridge_the_gap" in panels or any(set(row) != {"kaggle_cpu", "mac", "linux"}
            for panel in panels.values() for row in panel):
        raise ValueError("Expected complete matched host scores from independent training titles")
    return panels


def mac_weight(panels):
    numerator = denominator = Fraction()
    for rows in panels.values():
        scores = [s for row in rows for s in row.values()]
        scale = max(1, max(scores) - min(scores))
        for row in rows:
            difference = Fraction(row["mac"] - row["linux"], scale)
            residual = Fraction(row["kaggle_cpu"] - row["linux"], scale)
            numerator += difference * residual / len(rows)
            denominator += difference ** 2 / len(rows)
    return min(Fraction(1), max(Fraction(), numerator / denominator)) if denominator else Fraction()


def fit():
    sealed = OUT / "forecast.json"
    if sealed.exists():
        return read(sealed)
    hosted = LANDING / "hosted"
    status = json.loads((hosted / "status-history.jsonl").read_text().splitlines()[-1])
    request = read(LANDING / "private-request.json")
    numbered = f"{request['kernel']}/{request['version']}"
    if (status["status"] not in {"RUNNING", "QUEUED"} or status["kernel"] != numbered
            or (hosted / "outputs").exists() or (LANDING / "comparison.json").exists()):
        raise ValueError("The numbered test must still be pending with its results unopened")
    panels = prior_scores()
    weight = mac_weight(panels)
    linux = read(LANDING / "linux/forecast.json")
    plan = read(LANDING / "registration.json")
    if linux["registration"] != digest(LANDING / "registration.json") or linux["source"] != request["notebook_sha256"]:
        raise ValueError("Linux and Mac forecasts must identify the registered Kaggle rehearsal")
    scoring = plan["games"]["bridge_the_gap"]["brief"]["scoring"]
    predictions = []
    for condition, arms in plan["forecast"].items():
        for arm, mac in arms.items():
            other = linux["predictions"][condition][arm]
            if (mac["seed"], mac["notebook"]) != (other["seed"], other["notebook"]):
                raise ValueError("The two forecasts differ in seed or policy source")
            raw = (1-weight) * other["raw"] + weight * mac["raw"]
            capped = min(1., max(0., (float(raw) - scoring["idle"]) / (scoring["reference"] - scoring["idle"])))
            predictions.append(dict(condition=condition, arm=arm, seed=mac["seed"], source=mac["notebook"],
                                    mac=mac["raw"], linux=other["raw"], blend=float(raw), blend_capped=capped))
    result = dict(created_utc=datetime.now(timezone.utc).isoformat(), numbered=numbered, status_at_fit=status,
                  source_sha256=digest(Path(__file__)), earlier_games={g:len(rows) for g, rows in panels.items()},
                  history_sha256={s:digest(HISTORY / s) for s in SOURCES}, registration=digest(LANDING / "registration.json"),
                  linux_forecast=digest(LANDING / "linux/forecast.json"), mac_weight=str(weight),
                  leave_one_title_out={g:str(mac_weight({name:rows for name,rows in panels.items() if name != g}))
                                       for g in panels},
                  method="Convex raw-score least squares. Titles receive equal weight and use their observed training "
                         "score range as scale. A title with identical readings uses scale one. Round only for display.",
                  test="Four scores on two seeds of Bridge the Gap. Compare held-out raw MAE of both hosts and the "
                       "blend. Apply the registered idle and reference values to the predicted raw scores.",
                  predictions=predictions)
    save(sealed, result)
    return result


def settle():
    forecast = read(OUT / "forecast.json")
    scored = read(LANDING / "comparison.json")
    linux = read(LANDING / "linux/comparison.json")
    if (forecast["numbered"] != scored["numbered"] or scored["archive"] != linux["archive"]
            or scored["registration"] != forecast["registration"] or linux["forecast"] != forecast["linux_forecast"]
            or any(digest(HISTORY / s) != d for s,d in forecast["history_sha256"].items())):
        raise ValueError("The independent forecast and graded Kaggle result describe different inputs")
    cases = []
    for row in forecast["predictions"]:
        label, arm = row["condition"], row["arm"]
        game = scored["games"][label]
        result = game["players"][arm]
        other = linux["games"][label]["players"][arm]
        if (game["seed"] != row["seed"] or result["source"] != row["source"]
                or result["mac"] != row["mac"] or other["linux"] != row["linux"]
                or result["kaggle"] != other["kaggle"]):
            raise ValueError("The held-out score cannot be matched to its two forecasts")
        cases.append(dict(row, kaggle=result["kaggle"], kaggle_capped=result["kaggle_normalized"]))
    errors = {h: mean(abs(r[h] - r["kaggle"]) for r in cases) for h in ("mac", "linux", "blend")}
    result = dict(forecast_sha256=digest(OUT / "forecast.json"), archive=scored["archive"], numbered=scored["numbered"],
                  cases=cases, raw_mean_absolute_error=errors,
                  blend_capped_mean_absolute_error=mean(abs(r["blend_capped"] - r["kaggle_capped"]) for r in cases))
    save(OUT / "settlement.json", result)
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("fit", "settle"))
    args = parser.parse_args()
    result = fit() if args.action == "fit" else settle()
    print(json.dumps(result.get("raw_mean_absolute_error", result.get("predictions")), indent=2))
