"""Independently recheck the ball footprint while preserving the registered selection result."""

import argparse
import json

import numpy as np

from score import HERE, episode, read
from contacts import measure


def single_ball(mask):
    ys, xs = np.where(mask)
    remaining = set(zip(xs.tolist(), ys.tolist()))
    candidates = []
    while remaining:
        start = remaining.pop()
        pending, blob = [start], []
        while pending:
            x, y = pending.pop()
            blob.append((x, y))
            for yy in range(y - 1, y + 2):
                for xx in range(x - 1, x + 2):
                    neighbor = (xx, yy)
                    if neighbor in remaining:
                        remaining.remove(neighbor)
                        pending.append(neighbor)
        if 10 < len(blob) <= 105:
            xx, yy = zip(*blob)
            if 3 <= max(xx) - min(xx) <= 12 and 3 <= max(yy) - min(yy) <= 12:
                candidates.append((round(sum(xx) / len(xx)), round(sum(yy) / len(yy))))
    return candidates[0] if len(candidates) == 1 else None


def locate_component(image):
    pixels = np.asarray(image, dtype=np.int16)
    red, green, blue = pixels[424, 303:722].T
    orange = np.flatnonzero((red - blue > 110) & (red - green > 70)) + 303
    if len(orange) < 70 or not np.all(np.diff(orange) == 1):
        return None
    ball = single_ball(pixels[237:456, 303:721].max(axis=2) < 52)
    if ball is None:
        return None
    return ball[0] + 303, ball[1] + 237, int(orange[0]), int(orange[-1])


def report():
    study = HERE / "enclosed-paddle"
    saved = read(study / "outcomes.json")
    results = {}
    for layout, pair in saved.items():
        results[layout] = {}
        for role in ("installed", "trial"):
            original = pair[role]["events"]
            old = {(e["kind"], e["seconds"]) for e in original}
            revised = measure(episode(layout, role, study), locate_component)["events"]
            fresh = {(e["kind"], e["seconds"]) for e in revised}
            results[layout][role] = dict(
                registered_returns=pair[role]["returns"],
                registered_misses=pair[role]["misses"],
                component_returns=sum(e["kind"] == "return" for e in revised),
                component_misses=sum(e["kind"] == "miss" for e in revised),
                extra=[e for e in revised if (e["kind"], e["seconds"]) not in old],
                absent=[e for e in original if (e["kind"], e["seconds"]) not in fresh],
                spare_paddle_icons=pair[role]["spare_paddle_icons"],
            )
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = report()
    if args.check and result != read(HERE / "component-audit.json"):
        raise SystemExit(
            "Independent component audit differs from the published result"
        )
    print(json.dumps(result, indent=2))
