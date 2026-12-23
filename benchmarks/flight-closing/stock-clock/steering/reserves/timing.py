"""Compare two reserve-only observations after the normal steering picture has been decoded."""

from argparse import ArgumentParser
from hashlib import sha256
import inspect
import json
from math import ceil
from pathlib import Path
from statistics import median
import sys
from time import perf_counter_ns

from read import pictured_reserves
from verify import observations, photo


def native_counter(hud):
    # Compile only the unchanged reserve-reading prefix of the released function.
    # The following cash-reading code begins at a fixed rectangle. Pin that boundary.
    code, separator, _ = inspect.getsource(hud.read_panel).partition("    box = (579, 14, 745, 33)\n")
    assert separator and code.rstrip().endswith("ships = sum(slots) if slots == sorted(slots, reverse=True) else None")
    assert code.count("return {}") == 1
    space = vars(hud).copy()
    exec(code.replace("def read_panel(", "def native_slots(").replace("return {}", "return None") + "    return ships\n", space)
    return space["native_slots"], sha256(code.encode()).hexdigest()


def stats(values):
    ordered = sorted(ns / 1000 for ns in values)
    return {"median_us": median(ordered), "p95_us": ordered[ceil(.95 * len(ordered)) - 1]}


def measure(game, start):
    import practice_hud as hud
    from agent import game_frame
    from jpeg_rows import read_rectangle
    from PIL import Image
    from io import BytesIO

    native, fingerprint = native_counter(hud)
    rows = [r for r in observations(game) if r["seconds"] > start]
    before = photo(game / "decision-pictures", rows[0]["image_sha256"])
    with Image.open(BytesIO(before)) as im:
        assert im.width == 1600 and read_rectangle(before, *im.size, 1, (0, 0, 750, 45)) is not None
    elapsed = {"native": [], "reduced": []}
    for reverse in (False, True):
        for i, row in enumerate(rows):
            raw = photo(game / "decision-pictures", row["image_sha256"])
            image, _ = game_frame(raw)
            order = ("native", "reduced") if bool(i % 2) ^ reverse else ("reduced", "native")
            for method in order:
                began = perf_counter_ns()
                if method == "native":
                    value = native(hud.pictured_panel(raw))
                else:
                    value = pictured_reserves(image)
                took = perf_counter_ns() - began
                if method == "native":
                    assert value == row.get("ships")
                if i >= 10:
                    elapsed[method].append(took)
    report = {name: stats(values) for name, values in elapsed.items()}
    return {"source_decisions": len(rows), "samples_per_reader": len(elapsed["native"]),
            "native_prefix_sha256": fingerprint, "native_rectangle_accelerator": True,
            **report, "median_ratio": report["native"]["median_us"] / report["reduced"]["median_us"]}


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("game", type=Path)
    cli.add_argument("--stock-holdout", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.source.resolve()))
    print(json.dumps(measure(args.game, 170.2 if args.stock_holdout else -1), indent=2))
