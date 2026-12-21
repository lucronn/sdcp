"""Find isolated key holds and measure the pictured paddle before and after acceptance."""

import argparse
from functools import lru_cache
import json

import numpy as np

from compare import HERE, game, read


def paddle(image):
    row = np.asarray(image, dtype=np.int16)[424, 303:722]
    red, green, blue = row.T
    xs = np.flatnonzero((red - blue > 110) & (red - green > 70)) + 303
    if 70 <= len(xs) <= 90 and np.all(np.diff(xs) == 1):
        return (int(xs[0]) + int(xs[-1])) / 2


def strokes(actual):
    @lru_cache(maxsize=64)
    def center(key):
        return paddle(actual.image(key))

    found = []
    packets = actual.packets
    for i in range(1, len(packets) - 1):
        sent, accepted, later = packets[i - 1 : i + 2]
        if not sent["frame"] + 4 == accepted["frame"] == later["frame"] - 4:
            continue
        request, receipt = actual.rows[i - 1], actual.rows[i]["previous"]
        keys = request["params"].get("keys", [])
        if (
            request["tool"] != "hold_keys"
            or keys not in (["ArrowLeft"], ["ArrowRight"])
            or not receipt["ok"]
            or receipt["tool"] != "hold_keys"
            or receipt["frame"] != accepted["frame"]
            or any(receipt.get(k) for k in ("error", "dropped", "replaced"))
            or sent["held"]["keys"]
            or accepted["held"]["keys"] != keys
        ):
            continue
        positions = [center(p["image"]) for p in (sent, accepted, later)]
        if any(x is None for x in positions):
            continue
        direction = 1 if keys == ["ArrowRight"] else -1
        start, middle, end = positions
        found.append(
            dict(
                sent=sent["seconds"],
                accepted=accepted["seconds"],
                key=keys[0],
                duration_ms=request["params"]["duration_ms"],
                centers=positions,
                movement_at_acceptance=direction * (middle - start),
                movement_one_grid_later=direction * (end - middle),
                pictures=[p["image"] for p in (sent, accepted, later)],
            )
        )
    return found


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--check", action="store_true")
    args = cli.parse_args()
    result = strokes(game("D", "research"))
    assert result and all(abs(r["movement_at_acceptance"]) < 1 for r in result)
    if args.check:
        assert result == read(HERE / "timing.json")
    print(json.dumps(result, indent=2))
