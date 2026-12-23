"""Compare the frozen reserve reader with the photographed native HUD and time its incremental cost."""

from argparse import ArgumentParser
from collections import Counter
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent.parent))
from balances import photo
from read import pictured_reserves


def observations(game):
    return [json.loads(line) for line in (game / "turns.jsonl").read_bytes().splitlines()]


def evaluate(game, *, start, calibration_keys):
    from agent import game_frame
    from practice_hud import pictured_panel, read_flight_menu, read_panel

    rows = [row for row in observations(game) if row["seconds"] > start]
    stats = Counter()
    timing = []
    examples = {"disagree": [], "abstain": [], "numeric_on_unreadable_hud": [], "numeric_on_menu": []}
    unique = set()
    untrained = set()
    for row in rows:
        key = row["image_sha256"]
        raw = photo(game / "decision-pictures", key)
        image, _ = game_frame(raw)
        before = perf_counter_ns()
        count = pictured_reserves(image)
        timing.append(perf_counter_ns() - before)
        reference = read_panel(pictured_panel(raw)) or read_flight_menu(raw)
        native = reference.get("ships")
        assert native == row.get("ships") and bool(reference.get("menu")) == bool(row.get("menu"))
        unique.add(key)
        if key in calibration_keys:
            stats["matches_calibration_jpeg"] += 1
        else:
            untrained.add(key)
        category = None
        if type(native) is int:
            stats["native_readable"] += 1
            if count is None:
                category = "abstain"
            elif native != count:
                category = "disagree"
            else:
                stats["agreement"] += 1
        elif row.get("menu"):
            stats["menus"] += 1
            if count is not None:
                category = "numeric_on_menu"
        else:
            stats["native_unreadable"] += 1
            if count is not None:
                category = "numeric_on_unreadable_hud"
        if category:
            stats[category] += 1
            examples[category].append({"frame": row["frame"], "seconds": row["seconds"], "native": native,
                                       "reduced": count, "jpeg": key})
    coverage = (stats["agreement"] + stats["disagree"]) / stats["native_readable"]
    microseconds = sorted(value / 1000 for value in timing)
    p50 = median(microseconds)
    return {"rows": len(rows), "unique_pictures": len(unique), "unique_unseen_pictures": len(untrained),
            "counts": dict(stats), "coverage": coverage, "exceptions": examples,
            "time_us": {"p50": p50, "p95": microseconds[ceil(.95 * len(microseconds)) - 1]},
            "optics_passed": coverage >= .99 and stats["disagree"] == 0 and stats["numeric_on_menu"] == 0,
            "time_passed_on_this_host": p50 < 50}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for arg in ("source", "calibration_game", "test_game"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--stock-holdout", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    keys = {r["image_sha256"] for r in observations(args.calibration_game) if r["seconds"] <= 170.2}
    result = evaluate(args.test_game, start=170.2 if args.stock_holdout else -1, calibration_keys=keys)
    print(json.dumps(result, indent=2))
