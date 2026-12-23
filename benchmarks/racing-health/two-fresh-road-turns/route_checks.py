"""Compare complete route results on the two approaches and every two-tick 2x2 obstacle layout."""

import json
import sys
from argparse import ArgumentParser
from itertools import product
from pathlib import Path
from unittest.mock import patch

from ranked_route import ranked_route

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "first-contact-on-restart"))
import clearance
import pictured_escape as reference
from measure import parsed, read


def ranked(clear, car, prefix, stripe):
    return ranked_route(
        clear,
        car,
        prefix,
        stripe,
        keys=reference.KEYS,
        translate=reference.translate,
        horizon=reference.HORIZON,
    )


def tiny_layouts():
    # The upper-left corner also exercises clamped moves that reach the same cell.
    cells = {(8, 8): 1, (14, 8): 2, (8, 14): 4, (14, 14): 8}
    counting = {"full": 0, "short": 0, "blocked_prefix": 0}
    with patch.object(reference, "HORIZON", 2):
        for masks in product(range(16), repeat=2):

            def clear(x, y, t, masks=masks):
                return bool(masks[t - 1] & cells.get((x, y), 0))

            for prefix in (
                [],
                [[]],
                [["ArrowDown"]],
                [["ArrowLeft"]],
                [["ArrowRight"], []],
            ):
                args = clear, (8, 8, 1), prefix, 16
                original = reference.longest(*args)
                assert ranked(*args) == original, (masks, prefix, original)
                kind = (
                    "blocked_prefix"
                    if original["prefix_blocked"]
                    else "full"
                    if original["clear_ticks"] == 2
                    else "short"
                )
                counting[kind] += 1
    assert all(counting.values())
    return counting


def measured(root, kit):
    sys.path[:0] = [str(root / "pins/selected-held6/player"), str(kit)]
    import agent

    rows = {}
    targets = read(HERE.parent / "hold-the-racing-escape/next-turns.json")
    for road, record in targets.items():
        race = root / "original" / ("selected-" + road) / (road + "-player")
        packets = {r["frame"]: r for r in parsed(race, "packets.jsonl")}
        counts = {
            "requests": 0,
            "without_motion_or_car": 0,
            "full": 0,
            "short": 0,
            "blocked_prefix": 0,
        }
        stop = record["crash_frame"]
        for f in range(stop - 120, stop, 4):
            args = race, packets, agent, f
            old = clearance.decision(*args)
            with patch.object(clearance, "longest", ranked):
                new = clearance.decision(*args)
            assert old == new, (road, f)
            counts["requests"] += 1
            if "routes" not in old:
                counts["without_motion_or_car"] += 1
            for route in old.get("routes", {}).values():
                kind = (
                    "blocked_prefix"
                    if route["prefix_blocked"]
                    else "full"
                    if route["clear_ticks"] == 20
                    else "short"
                )
                counts[kind] += 1
        rows[road] = counts
    return {"pictured": rows, "two_tick_layouts": tiny_layouts()}


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("kit", type=Path)
    p.add_argument("--check", action="store_true")
    a = p.parse_args()
    data = measured(a.root.resolve(), a.kit.resolve())
    dest = HERE / "route-checks.json"
    if a.check:
        assert read(dest) == data
    else:
        dest.write_text(json.dumps(data, indent=2) + "\n")
    print(data)
