"""Measure paddle encounters in the two archived 1024 × 768 Breakout runs."""

import argparse
from functools import lru_cache
import json
from pathlib import Path
import sys

import numpy as np

HERE = Path(__file__).resolve().parent
STARTS = HERE.parent.parent
sys.path.insert(0, str(STARTS))
from results import Episode, read


def episodes():
    for name, folder, identity in (
        ("keyboard_start_trial", STARTS / "bricks-trial", STARTS / "identity.json"),
        ("selected", HERE, HERE.parent / "picture-fit/identity.json"),
    ):
        yield name, Episode(folder, read(identity)["trial"])


def locate(image):
    # Measured in the empty opening. The orange paddle crosses this row.
    # The black ball is the only isolated dark core over the open stone floor.
    pixels = np.asarray(image, dtype=np.int16)
    red, green, blue = pixels[424, 303:722].T
    orange = np.flatnonzero((red - blue > 110) & (red - green > 70)) + 303
    if len(orange) < 70 or not np.all(np.diff(orange) == 1):
        return None
    floor = pixels[237:456, 303:721]
    y, x = np.where(floor.max(axis=2) < 52)
    if not (10 < len(x) <= 105 and 3 <= np.ptp(x) <= 12 and 3 <= np.ptp(y) <= 12):
        return None
    return (
        int(round(x.mean())) + 303,
        int(round(y.mean())) + 237,
        int(orange[0]),
        int(orange[-1]),
    )


def classify(window):
    # Five consecutive 50 ms pictures must show a continuous approach and
    # departure. A stationary ball reappearing on a paddle is a new serve.
    if any(sample is None for sample in window):
        return None
    if any(
        max(abs(a[0] - b[0]), abs(a[1] - b[1])) > 20 for a, b in zip(window, window[1:])
    ):
        return None
    before, near, center, after, last = window
    x, y, left, right = center
    if not before[1] < near[1] < y:
        return None
    # Paddle top is row 418. Between 20 Hz pictures, the ball can turn
    # around before its center is photographed at the exact contact point.
    if 406 <= y <= 418 and left <= x <= right and y > after[1] > last[1]:
        return "return"
    if near[1] <= 418 < y < after[1] < last[1] and (x + 5 < left or x - 5 > right):
        return "miss"
    return None


def measure(episode, locator=locate):
    @lru_cache(maxsize=None)
    def sample(key):
        return locator(episode.image(key))

    events = []
    for tick in sorted(episode.by_frame):
        ticks = range(tick - 2, tick + 3)
        if not all(frame in episode.by_frame for frame in ticks):
            continue
        keys = [episode.by_frame[frame] for frame in ticks]
        window = [sample(key) for key in keys]
        kind = classify(window)
        if kind:
            evidence = [
                dict(
                    frame=frame, jpeg=key, ball=list(point[:2]), paddle=list(point[2:])
                )
                for frame, key, point in zip(ticks, keys, window, strict=True)
            ]
            events.append(dict(kind=kind, seconds=tick / 20, evidence=evidence))
    return dict(
        notebook=episode.practice["notebook_sha256"],
        seed=episode.practice["seed"],
        frames=len(episode.frames),
        decisions=len(episode.rows),
        missing_decision_frames=episode.missing,
        events=events,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    report = {name: measure(episode) for name, episode in episodes()}
    if args.check and report != read(HERE / "contacts.json"):
        raise SystemExit("The pictured encounters differ from contacts.json")
    print(json.dumps(report, indent=2))
