"""Score spatial prediction and matched actions on twelve whole games held out from fitting."""
from argparse import ArgumentParser
from collections import Counter
import json
from pathlib import Path
from time import perf_counter_ns

import numpy as np

import forecast
import observations
import train


HERE = Path(__file__).resolve().parent
METHODS = ("still", "recent", "vision", "action")
TARGETS = dict(basic_gain=0.10, command_gain=0.01, games=8, different_pairs=8, p95_ms=25)
PROGRAMS = ("observations.py", "forecast.py", "train.py", "evaluate.py")


def predict_batches(model, data):
    return np.concatenate([forecast.predict(model, data[i:i+32]) for i in range(0, len(data), 32)])


def errors(predictions, target):
    return np.square(predictions.astype(np.float64) - target).mean(axis=(1, 2))


def compare_pair(pair, data, target, predictions, title, maps):
    i, j = pair["rows"]
    assert data["ms"][i] != data["ms"][j]
    assert data["held"][i] == data["held"][j] and np.array_equal(data["images"][i], data["images"][j])
    np.testing.assert_allclose(predictions["vision"][i], predictions["vision"][j], rtol=0, atol=1e-6)
    labels = target[[i, j]]
    result = predictions["action"][[i, j]]
    paired = float(errors(result, labels).mean())
    swapped = float(errors(result, labels[::-1]).mean())
    if np.array_equal(*labels):
        outcome = "identical"
    elif abs(paired - swapped) <= 1e-9:
        outcome = "tie"
    else:
        outcome = "correct" if paired < swapped else "reversed"
    key = title + "_" + str(pair["frame"])
    assert key not in maps
    maps[key] = np.stack((data["images"][i, -1] / np.float32(255),
                          predictions["vision"][i], result[0], result[1], labels[0], labels[1]))
    return dict(pair, ms=[int(data["ms"][k]) for k in (i, j)], key=key, paired=paired,
                swapped=swapped, outcome=outcome)


def grade(title, source, study, models, maps, samples):
    data, report, batch = observations.windows(study, source, collect_timing=True)
    assert len(batch) == 20
    samples.extend(batch)
    x = train.planes(data["images"], data["held"], data["ms"])
    y = data["target"].astype(np.float32) / 32
    # Keep future images confined to y. Channel four is the observed recent movement.
    predictions = {"still": np.zeros_like(y), "recent": x[:, 4]}
    predictions["action"] = predict_batches(models["action"], x)
    x[:, 6:] = 0
    predictions["vision"] = predict_batches(models["vision"], x)
    moving = y.any(axis=(1, 2))
    report.update(moving=int(moving.sum()), all_mse={}, moving_mse={})
    for name in METHODS:
        loss = errors(predictions[name], y)
        assert np.isfinite(loss).all()
        report["all_mse"][name] = float(loss.mean())
        if moving.any():
            report["moving_mse"][name] = float(loss[moving].mean())
    report["pairs"] = [compare_pair(p, data, y, predictions, title, maps) for p in report["pairs"]]
    return report


def timings(model, samples):
    def run(sample):
        start = perf_counter_ns()
        result = forecast.single(model, *sample)
        elapsed = (perf_counter_ns() - start) / 1e6
        assert result.shape == (20, 32) and np.isfinite(result).all()
        return elapsed

    first = run(samples[0])
    warm = [run(s) for s in samples]
    return dict(first_ms=first, count=len(warm), p50_ms=float(np.median(warm)),
                p95_ms=float(np.percentile(warm, 95)), maximum_ms=max(warm))


def aggregate(games, timing):
    def means(key):
        return {m: float(np.mean([g[key][m] for g in games.values() if m in g[key]])) for m in METHODS}

    totals = {k: sum(g[k] for g in games.values())
              for k in ("steps", "incomplete", "duplicates", "roles", "examples", "moving")}
    assert totals["steps"] == totals["incomplete"] + totals["duplicates"] + totals["examples"]
    overall = means("all_mse")
    basic_gain = 1 - overall["action"] / min(overall["still"], overall["recent"])
    command_gain = 1 - overall["action"] / overall["vision"]
    wins = [k for k, g in games.items() if g["all_mse"]["action"] < g["all_mse"]["vision"]]
    forks = [p for g in games.values() for p in g["pairs"]]
    counts = Counter(p["outcome"] for p in forks)
    eligible = len(forks) - counts["identical"]
    checks = dict(basic_gain=basic_gain >= TARGETS["basic_gain"],
                  command_gain=command_gain >= TARGETS["command_gain"],
                  games=len(wins) >= TARGETS["games"],
                  pairs=eligible >= TARGETS["different_pairs"] and 2*counts["correct"] > eligible,
                  time=timing["p95_ms"] < TARGETS["p95_ms"])
    return dict(totals=totals, all_mse=overall, moving_mse=means("moving_mse"), wins=wins,
                moving_games=sum(bool(g["moving"]) for g in games.values()),
                basic_gain=basic_gain, command_gain=command_gain,
                pairs=dict(counts=counts, total=len(forks), different=eligible,
                           after_first_second=sum(p["frame"] > 20 for p in forks)),
                checks=checks, passed=all(checks.values()))


def compare_saved(actual, prior):
    """Require identical choices and counts, with tolerance for floating point accumulation."""
    if isinstance(actual, dict):
        assert actual.keys() == prior.keys()
        for key in actual:
            compare_saved(actual[key], prior[key])
    elif isinstance(actual, list):
        for a, b in zip(actual, prior, strict=True):
            compare_saved(a, b)
    elif isinstance(actual, float):
        assert np.isclose(actual, prior, atol=1e-8, rtol=1e-5), (actual, prior)
    else:
        assert actual == prior, (actual, prior)


def run(mode, study, training, folder):
    models, card = forecast.parameters(folder)
    check = forecast.check_export(models, card, training)
    _, test = observations.partitions(study)
    frozen = dict(source={n: observations.digest(HERE / n) for n in PROGRAMS},
                  rules=TARGETS, registration=observations.PANELS, weights=card["weights"],
                  training=train.INPUTS, fit=observations.digest(folder / "fit.json"))
    lock = folder / "freeze.json"
    if mode == "freeze" and not lock.exists():
        observations.save(lock, frozen)
    assert json.loads(lock.read_bytes()) == frozen, "Registered inputs changed"
    print("Freeze", observations.digest(lock), "export error", check, flush=True)
    if mode == "freeze":
        return
    maps, games, samples = {}, {}, []
    for title, source in test.items():
        games[title] = grade(title, source, study, models, maps, samples)
        print(title, games[title]["examples"], flush=True)
    timing = timings(models["action"], samples)
    summary = aggregate(games, timing)
    print("Summary", json.dumps(summary), "timing", timing, flush=True)
    path, predictions = folder / "results.json", folder / "pairs.npz"
    report = dict(freeze=observations.digest(lock), export_error=check, summary=summary,
                  games=games, timing=timing)
    if mode == "record":
        if path.exists() or predictions.exists():
            raise FileExistsError("Use a fresh results directory")
        with predictions.open("xb") as handle:
            np.savez_compressed(handle, **maps)
        observations.save(path, dict(report, predictions=observations.digest(predictions)))
        return
    prior = json.loads(path.read_bytes())
    assert prior.pop("predictions") == observations.digest(predictions)
    assert max(prior["export_error"].values()) < 0.0001
    assert prior["summary"] == aggregate(prior["games"], prior["timing"])
    compare_saved(dict(report, timing=prior["timing"], export_error=prior["export_error"]), prior)
    with np.load(predictions, allow_pickle=False) as saved:
        assert set(saved.files) == set(maps)
        for key, values in maps.items():
            np.testing.assert_allclose(saved[key], values, rtol=1e-5, atol=0.00001)
    print("Verified", len(games), "games and", len(maps), "paired forecasts")


if __name__ == "__main__":
    if not __debug__:
        raise RuntimeError("Keep evidence assertions enabled")
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("freeze", "record", "check"))
    for key in ("study", "training", "folder"):
        cli.add_argument(key, type=lambda p: Path(p).resolve())
    args = cli.parse_args()
    run(args.mode, args.study, args.training, args.folder)
