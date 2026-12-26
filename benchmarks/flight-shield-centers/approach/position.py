"""Measure where the hull goes after the next reported movement in an archived game."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from math import hypot
from pathlib import Path
import sys

import numpy as np


def axis(keys):
    dx = int("d" in keys) - int("a" in keys)
    dy = int("s" in keys) - int("w" in keys)
    return np.array([dx, dy]) / max(1, hypot(dx, dy))


def samples(game):
    from agent import game_frame, player_ship, white_pixels
    history = []
    rows = []
    for line in (game / "turns.jsonl").read_text().splitlines():
        turn = json.loads(line)
        key = turn["image_sha256"]
        jpeg = (game / "decision-pictures" / (key + ".jpg")).read_bytes()
        if sha256(jpeg).hexdigest() != key:
            raise ValueError("The decision picture differs from its digest")
        picture, _ = game_frame(jpeg)
        r,g,b = picture.split()
        hull = player_ship(r,g,b,white_pixels(r,g,b))
        receipt = turn["previous"] or {}
        if (hull is None or not (6 < hull[0] < 194 and 6 < hull[1] < 107) or
                turn["tool"] != "sequence" or not receipt.get("ok") or receipt.get("tool") != "sequence" or
                any(receipt.get(k) for k in ("replaced","dropped","error"))):
            history.clear()
            continue
        steps = turn["params"]["steps"]
        keys = steps[0].get("keys", [])
        if any(step.get("keys", []) != keys for step in steps):
            history.clear()
            continue
        if history and (turn["frame"] - history[-1][0] != 4 or
                        not history[-1][0] < receipt["run_frame"] <= turn["frame"]):
            history.clear()
        history.append((turn["frame"], np.asarray(hull), axis(keys)))
        if len(history) < 3:
            continue
        older, current, later = history[-3:]
        drift = current[1] - older[1]
        actual = later[1] - current[1]
        if max(np.linalg.norm(drift), np.linalg.norm(actual)) <= 14:
            rows.append((drift, older[2], actual))
    return np.asarray(rows)


def evaluate(rows, drift_factor, key_speed):
    drift, keys, actual = rows[:,0], rows[:,1], rows[:,2]
    def errors(predicted):
        distances = np.linalg.norm(actual - predicted, axis=1)
        return dict(median_px=round(float(np.median(distances)),3),
                    p90_px=round(float(np.percentile(distances,90)),3),
                    mean_px=round(float(np.mean(distances)),3))
    return dict(turns=len(rows), copied_displacement=errors(drift),
                confirmed_key=errors(drift_factor * drift + key_speed * keys))


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("installed", type=Path)
    p.add_argument("organizer", type=Path)
    p.add_argument("games", nargs="+", type=Path)
    p.add_argument("--output", type=Path)
    args = p.parse_args()
    sys.path[:0] = [str(args.installed.resolve()), str(args.organizer.resolve())]
    games = {path.name: samples(path) for path in args.games}
    first = next(iter(games.values()))
    factors = np.linalg.lstsq(np.column_stack((first[:,0].flatten(), first[:,1].flatten())),
                              first[:,2].flatten(), rcond=None)[0]
    velocity = round(float(factors[0]), 2)
    speed = round(float(factors[1]), 1)
    results = dict(calibration=next(iter(games)), drift_factor=velocity, normalized_key_speed=speed,
                   games={name:evaluate(data, velocity, speed) for name,data in games.items()})
    output = json.dumps(results,indent=2) + "\n"
    if args.output: args.output.write_text(output)
    print(output, end="")
