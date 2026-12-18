"""Fit on one archived baseline game and report each other archive separately."""

import gzip
import json
import sys
from math import dist, hypot
from pathlib import Path
from statistics import median

import numpy as np


def sample_rows(path):
    with gzip.open(path, "rt") as f:
        rows = list(map(json.loads, f))
    inputs, outcomes = [], []
    for p, r, n in zip(rows, rows[1:], rows[2:]):
        if (
            (r["frame"] - p["frame"], n["frame"] - r["frame"]) != (4, 4)
            or not r["previous_ok"]
            or r["dropped"]
            or p["action"] != "sequence"
        ):
            continue
        if r.get("ships") is None or any(
            t.get("ship") is None or t.get("ships") != r["ships"] for t in (p, r, n)
        ):
            continue
        if max(dist(p["ship"], r["ship"]), dist(r["ship"], n["ship"])) > 15:
            continue
        keys = p["keys"]
        vector = np.array(
            [int("d" in keys) - int("a" in keys), int("s" in keys) - int("w" in keys)]
        )
        unit = vector / (hypot(*vector) or 1)
        inputs.append(np.column_stack([np.subtract(r["ship"], p["ship"]), unit]))
        outcomes.append(np.subtract(n["ship"], r["ship"]))
    return np.array(inputs), np.array(outcomes)


if __name__ == "__main__":
    root = Path(sys.argv[1])
    sets = {
        str(f.parent.relative_to(root)): sample_rows(f)
        for f in sorted(root.glob("*/*/readings.jsonl.gz"))
    }
    x, y = sets["181207/base"]
    fit = np.linalg.lstsq(x.reshape(-1, 2), y.ravel(), rcond=None)[0]
    scores = {}
    for k, (x, y) in sets.items():
        scores[k] = {
            "samples": len(y),
            "old_median_px": round(
                median(np.linalg.norm(x @ [1.0, 0.0] - y, axis=1)), 3
            ),
            "held_median_px": round(
                median(np.linalg.norm(x @ [0.25, 7.5] - y, axis=1)), 3
            ),
        }
    print(
        json.dumps(
            {
                "training": "181207/base",
                "fit": fit.tolist(),
                "frozen": [0.25, 7.5],
                "archived": scores,
            },
            indent=2,
        )
    )
