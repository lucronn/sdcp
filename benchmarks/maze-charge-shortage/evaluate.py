"""Reconcile every learned budget against the crossing that supplied it and check both date gates."""

import gzip
import json
from hashlib import sha256
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-battery-pairs"))
from score import (
    accepted,
    action,
    charge_summary,
    minimum,
    observed_crossing,
    optical,
    read_day,
)


def stepwise(crossing, charge):
    for before, after in zip(crossing, crossing[1:]):
        delta = after["hud"]["battery"] - before["hud"]["battery"]
        charge = min(49, charge + delta) if delta > 0 else charge + delta
        if charge < 1:
            return None
    return charge


def learned_decisions(folder):
    events = json.loads((folder / "pairs.json").read_bytes())
    with gzip.open(folder / "run.json.gz") as f:
        rows = {r["frame"]: r for r in json.load(f)["turns"]}
    results = []
    for event in events:
        if not event["witness"] or event["before"]:
            continue
        f = event["frame"]
        s, end = event["witness"]
        crossing = observed_crossing(rows, s, end)
        assert s < end < f and crossing
        first, now = rows[s], rows[f]
        assert (
            first["maze_tiles"] == now["maze_tiles"]
            and now["maze_tiles"].index("@") == event["player"]
        )
        assert first["hud"]["floor"] == now["hud"]["floor"] == event["floor"]
        assert first["grid_frames"] == now["grid_frames"] == 4
        assert rows[s - 4]["maze_tiles"] == rows[f - 4]["maze_tiles"]
        assert action(rows[s - 4]) == action(rows[f - 4])
        assert accepted(first, rows[s - 4]) and accepted(now, rows[f - 4])
        assert now["hud"]["nutrients"] == event["food"] and first["params"] == {
            "key": event["proposed"]
        }
        assert first["tool"] == now["tool"] == "press_key"
        assert crossing[-1]["hud"]["nutrients"] > first["hud"]["nutrients"]
        assert crossing[-1]["hud"]["battery"] < first["hud"]["battery"]
        net, min_start, ceiling = charge_summary(crossing)
        required = minimum(crossing[-1]["maze_tiles"])
        assert event["transfer"] == dict(
            start_frame=s,
            exit_frame=end,
            change=net,
            minimum_start=min_start,
            ceiling=ceiling,
            next_room_minimum=required,
        )
        for initial in range(1, 51):
            assert stepwise(crossing, initial) == (
                min(initial + net, ceiling) if initial >= min_start else None
            )
        charge = now["hud"]["battery"]
        forecast = stepwise(crossing, charge)
        assert charge == event["charge"] and forecast == event["forecast"]
        divert = forecast is not None and 0 < forecast < required
        assert divert == bool(event["result"])
        assert now["params"] == {"key": event["result"] or event["proposed"]}
        actual = observed_crossing(rows, f)
        results.append(
            dict(
                frame=f,
                source=[s, end],
                starting=charge,
                forecast=forecast,
                required=required,
                issued=now["params"]["key"],
                diverted=divert,
                picture=now["image_sha256"],
                archived_picture=optical(folder, now),
                actual_exit=dict(frame=actual[-1]["frame"], **actual[-1]["hud"])
                if actual
                else None,
            )
        )
    return results


def run(day, folder):
    result = read_day(day, folder)
    choices = learned_decisions(folder)
    assert all(s["ordinary_moves_away_from_both"] for s in result["redirects"])
    assert [s["frame"] for s in result["redirects"]] == [
        c["frame"] for c in choices if c["diverted"]
    ]
    if day == "april":
        peak = max(result["candidate"]["attempts"], key=lambda a: a["peak"])
        with gzip.open(folder / "run.json.gz") as stream:
            turns = json.load(stream)["turns"]
        row = next(r for r in turns if r["frame"] == peak["peak_frame"])
        assert optical(folder, row) and row["hud"]["score"] == peak["peak"]
        result["peak_room"] = dict(
            frame=row["frame"],
            picture=row["image_sha256"],
            hud=row["hud"],
            stationary_minimum=minimum(row["maze_tiles"]),
        )
    return dict(**result, learned=choices)


def report():
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((HERE / "shortage.patch").read_bytes()).hexdigest() == ids["patch"]
    assert (HERE / "mac-replay.json").read_bytes() == (
        HERE / "linux-replay.json"
    ).read_bytes()
    days = {d: dict(initial=run(d, HERE / d)) for d in ("april", "september")}

    def passes(day, r):
        return (
            r["candidate"]["peak"] > 352
            if day == "april"
            else r["candidate"]["peak"] >= 1504
        )

    gate = all(passes(d, r["initial"]) for d, r in days.items())
    repeats = [d for d, r in days.items() if gate and r["initial"]["missing"]]
    for d in days:
        dest = HERE / (d + "-repeat")
        if dest.exists():
            assert d in repeats
            days[d]["repeat"] = run(d, dest)
    eligible = gate and all(
        (d not in repeats or "repeat" in r)
        and r.get("repeat", r["initial"])["candidate"]["clean"]
        and passes(d, r.get("repeat", r["initial"]))
        for d, r in days.items()
    )
    if not eligible:
        installed = json.loads((HERE / "registries.json").read_bytes())
        assert set(installed) == {"mac", "linux"}
        for reg in installed.values():
            assert reg == dict(
                target="by-sha256/" + ids["selected"] + ".ipynb",
                notebook=ids["selected"],
                agent=ids["selected_agent"],
            )
    return dict(
        dates=days,
        score_gate=gate,
        required_repeats=repeats,
        eligible_for_qualification=eligible,
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
