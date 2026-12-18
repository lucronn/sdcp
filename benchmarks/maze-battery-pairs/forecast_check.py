"""Check the first prior-exit forecast per revisited floor on the selected notebook's two full games."""

import gzip
import json
from collections import defaultdict
from functools import lru_cache
from itertools import groupby
from statistics import median

from score import (
    DATES,
    PREVIOUS,
    accepted,
    minimum,
    observed_crossing,
    ordinary_exit_forecast,
    charge_summary,
)


def signature(row, previous):
    hud = row.get("hud")
    if not (
        hud
        and row.get("maze_tiles")
        and previous
        and previous.get("maze_tiles")
        and previous.get("hud")
        and row["tool"] == "press_key"
        and row["params"].get("key", "").startswith("Arrow")
        and hud["floor"] == previous["hud"]["floor"]
        and accepted(row, previous)
    ):
        return None
    return (
        hud["floor"],
        row["grid_frames"],
        previous["maze_tiles"],
        previous["tool"],
        previous["params"].get("key"),
        row["maze_tiles"],
        row["params"]["key"],
    )


@lru_cache(maxsize=128)
def threshold(stationary):
    return minimum(stationary)


def check_summary(segment):
    change, low, ceiling = charge_summary(segment)
    for initial in range(1, 51):
        raw = initial
        for a, b in zip(segment, segment[1:]):
            delta = b["hud"]["battery"] - a["hud"]["battery"]
            raw = min(49, raw + delta) if delta > 0 else raw + delta
            if raw <= 0:
                raw = None
                break
        assert raw == (min(initial + change, ceiling) if initial >= low else None)


def review(name):
    with gzip.open(PREVIOUS / (name + "-control-repeat") / "run.json.gz") as f:
        game = json.load(f)
    turns = game["turns"]
    rows = {r["frame"]: r for r in turns}
    history = {}
    checks = []
    tested = set()
    for i, attempt in enumerate(game["attempts"]):
        start = attempt["first_observed_frame"]
        stop = (
            game["attempts"][i + 1]["first_observed_frame"]
            if i + 1 < len(game["attempts"])
            else 12000
        )
        live = [
            r
            for r in turns
            if start <= r["frame"] < stop and r.get("hud") and r.get("maze_tiles")
        ]
        for floor, group in groupby(live, key=lambda r: r["hud"]["floor"]):
            room = list(group)
            next_history = {}
            measured = False
            for r in room:
                f = r["frame"]
                identity = signature(r, rows.get(f - 4))
                if not identity:
                    continue
                source = history.get(identity)
                # Choose the first match before inspecting this visit's future.
                if not measured and source is not None:
                    assert source[-1]["frame"] < f
                    pred = ordinary_exit_forecast(source, r["hud"]["battery"])
                    if pred is not None:
                        measured = True
                        endpoints = (source[0]["frame"], source[-1]["frame"])
                        if endpoints not in tested:
                            check_summary(source)
                            tested.add(endpoints)
                        actual = observed_crossing(rows, f)
                        expected_room = source[-1]["maze_tiles"].replace("f", ".")
                        need = threshold(expected_room)
                        end = actual[-1] if actual else None
                        same = bool(
                            end and end["maze_tiles"].replace("f", ".") == expected_room
                        )
                        checks.append(
                            dict(
                                attempt=i + 1,
                                floor=floor,
                                frame=f,
                                source=source[0]["frame"],
                                source_exit=source[-1]["frame"],
                                expected=pred,
                                actual=end["hud"]["battery"] if end else None,
                                minimum=need,
                                same_next_room=same,
                            )
                        )
                # An observation can enter memory only after reaching the next pictured floor.
                seg = observed_crossing(rows, f)
                if seg and ordinary_exit_forecast(seg, r["hud"]["battery"]) is not None:
                    next_history[identity] = seg
            history.update(next_history)
    comparable = [e for e in checks if e["same_next_room"] and e["minimum"] is not None]
    errors = [abs(e["expected"] - e["actual"]) for e in comparable]
    states = defaultdict(int)
    for e in comparable:
        states[(e["expected"] >= e["minimum"], e["actual"] >= e["minimum"])] += 1
    return dict(
        first_forecasts=len(checks),
        source_segments_checked=len(tested),
        starting_balances_checked=50 * len(tested),
        no_witnessed_exit=sum(e["actual"] is None for e in checks),
        comparable=len(comparable),
        exact=sum(x == 0 for x in errors),
        median_absolute_error=median(errors) if errors else None,
        enough_both=states[True, True],
        short_both=states[False, False],
        predicted_enough_observed_short=states[True, False],
        predicted_short_observed_enough=states[False, True],
        cases=checks,
    )


if __name__ == "__main__":
    print(json.dumps({day: review(day) for day in DATES}, indent=2))
