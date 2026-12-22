"""Fit a four-frame vertical response on one camera feed and test on other recordings."""

import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from referee import read_scene


def observations(folder):
    packets = json.loads((folder / "pictures.json").read_bytes())
    result = []
    for p in packets:
        jpeg = (folder / "pictures" / (p["image"] + ".jpg")).read_bytes()
        center, _, over = read_scene(jpeg)
        if over:
            break
        # Half-size referee camera to the participant's 320 x 240 thumbnail.
        y = center[1] * 0.8 if center else None
        result.append((y, int(bool(p["held"]["keys"]))))
    return result


def samples(rows, horizon):
    for i in range(10, len(rows) - horizon):
        window = rows[i - 1 : i + horizon + 1]
        if any(y is None or not 36 < y < 226 for y, _ in window):
            continue
        yield window


def fit(rows):
    x, y = [], []
    for (previous, _), (current, held), (following, requested) in samples(rows, 1):
        # The next decision arrives before the newly requested key has a
        # repeatable effect on displacement. Fit only the acknowledged key.
        x.append([current - previous, 1, held])
        y.append(following - current)
    return np.linalg.lstsq(x, y, rcond=None)[0]


def forecast_error(rows, weights, steps):
    errors = []
    for window in samples(rows, steps):
        previous, current = (v[0] for v in window[:2])
        delta = current - previous
        held = window[1][1]
        for _, requested in window[2:]:
            delta = weights[0] * delta + weights[1] + weights[2] * held
            current += delta
            held = requested
        errors.append(abs(current - window[-1][0]) * 2.5)
    return {
        "windows": len(errors),
        "median_px": round(float(np.median(errors)), 2),
        "p95_px": round(float(np.percentile(errors, 95)), 2),
    }


def calibrate(games):
    # Both input files are public original releases. Only October fits the model.
    rows = {k: observations(games / (k + "-released")) for k in ("B", "E")}
    weights = np.round(fit(rows["B"]), 3).tolist()
    return {
        "fit_course": "B",
        "weights": weights,
        "distance_errors": {
            k: {str(n): forecast_error(v, weights, n) for n in (1, 5, 15)}
            for k, v in rows.items()
        },
    }
