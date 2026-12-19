"""Check the two independent flower arrivals, the real changed control and its resulting HUD."""

from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-battery-pairs"))
from score import (
    DATES,
    PREVIOUS,
    accepted,
    first_change,
    first_moves,
    optical,
    read_game,
)
from verify import ARROWS

PARENT = HERE.parent / "maze-charge-shortage"


def window(rows, frame, first, last):
    group = [rows[i] for i in range(frame + first, frame + last + 1, 4)]
    assert all(
        accepted(b, a) and a["grid_frames"] == b["grid_frames"] == 4
        for a, b in zip(group, group[1:])
    )
    return group


def arrived(rows, f):
    old, hold, at = window(rows, f, -8, 0)
    a, b = old["maze_tiles"], at["maze_tiles"]
    p = b.index("@")
    direction = old["params"]["key"]
    assert (
        old["tool"] == "press_key"
        and direction in ARROWS
        and a.index("@") + ARROWS[direction] == p
    )
    assert (
        hold["tool"] == "skip" and hold["maze_tiles"] == a and hold["hud"] == old["hud"]
    )
    assert (
        a[p] in ".b"
        and old["hud"]["floor"] == at["hud"]["floor"]
        and old["hud"]["nutrients"] == at["hud"]["nutrients"]
    )
    assert (
        old["hud"]["battery"] + (5 if a[p] == "b" else -1) == at["hud"]["battery"] < 49
    )
    terrain = a.translate(str.maketrans("@f", ".."))
    assert terrain[:p] + "." + terrain[p + 1 :] == b.translate(
        str.maketrans("@f", "..")
    )
    return (a, direction, b), p


def prove(event, rows, folder, events, check_budget=None):
    f = event["frame"]
    row = rows[f]
    b = row["maze_tiles"]
    h = row["hud"]
    ordinary, key = event["ordinary"], event["key"]
    assert (
        row["tool"] == "press_key" and row["params"] == {"key": key} and key != ordinary
    )
    assert (h["floor"], h["battery"], h["nutrients"]) == (
        event["floor"],
        event["charge"],
        event["food"],
    )
    ident, p = arrived(rows, f)
    neighbors = {
        k: p + d
        for k, d in ARROWS.items()
        if 0 <= p + d < 600 and abs(p % 30 - (p + d) % 30) <= 1
    }
    target = neighbors[key]
    assert (
        b[target] == b[neighbors[ordinary]] == "."
        and target == event["tile"]
        and all(b[n] != "f" for n in neighbors.values())
    )
    budget = first_moves(b, h["battery"])[key]
    if check_budget is None:
        assert budget >= max(1, event["reserve"] or 0)
    else:
        check_budget(event, events, row, budget)
    s, t = event["witnesses"]
    evidence = []
    for early, later in ((s, t), (t, f)):
        assert early + 8 < later and arrived(rows, early) == (ident, p)
        assert any(
            r.get("hud") and r["hud"]["floor"] != h["floor"]
            for n, r in rows.items()
            if early < n < later
        )
        start, wait, end = window(rows, early, 0, 8)
        assert start["tool"] == "press_key" and start["params"] == {"key": ordinary}
        assert (
            wait["tool"] == "skip"
            and wait["maze_tiles"] == b
            and wait["hud"] == start["hud"]
        )
        assert (
            end["maze_tiles"].index("@") == neighbors[ordinary]
            and end["hud"]["nutrients"] == start["hud"]["nutrients"]
        )
        assert end["hud"]["battery"] == start["hud"]["battery"] - 1
        assert [
            k
            for k, n in neighbors.items()
            if b[n] == "." and end["maze_tiles"][n] == "f"
        ] == [key]
        assert any(
            e["kind"] == "sample"
            and e["frame"] == early
            and e["arrival"] == key
            and e["ordinary"] == ordinary
            for e in events
        )
        evidence.append(
            dict(
                frame=early,
                after=early + 8,
                originals=[optical(folder, x) for x in (start, end)],
            )
        )
        assert all(evidence[-1]["originals"])
    response = []
    for stamp in range(f, min(f + 36, max(rows)) + 1, 4):
        new = rows.get(stamp)
        if (
            not new
            or not new.get("maze_tiles")
            or not new.get("hud")
            or new["hud"]["floor"] != h["floor"]
        ):
            break
        if stamp > f and not accepted(new, rows[stamp - 4]):
            break
        response.append(
            dict(
                frame=stamp,
                player=new["maze_tiles"].index("@"),
                charge=new["hud"]["battery"],
                nutrients=new["hud"]["nutrients"],
                tool=new["tool"],
                params=new["params"],
                original=optical(folder, new),
            )
        )
    first = next((x for x in response if x["player"] != p), None)
    target_rows = []
    if first and first["player"] == target:
        for x in response[response.index(first) :]:
            if x["player"] != target:
                break
            target_rows.append(x)
    assert response and all(x["original"] for x in response)
    # An action at a new frame follows that frame's picture. Later arrows
    # can also collect food, so only credit the first arrow's own response.
    immediate = []
    for row_after in response[1:]:
        immediate.append(row_after)
        if row_after["tool"] != "skip":
            break
    caught = next((x for x in immediate if x["nutrients"] == h["nutrients"] + 1), None)
    if caught:
        ix = response.index(caught)
        assert ix > 0 and caught["player"] in (p, target)
        assert caught["charge"] == min(49, response[ix - 1]["charge"] + 10)
    return dict(
        frame=f,
        ordinary=ordinary,
        changed_to=key,
        player=p,
        tile=target,
        start=h,
        miss_budget=budget,
        source=evidence,
        original=optical(folder, row),
        arrived=bool(target_rows),
        caught=caught,
        response=response,
    )


def evaluate(day, folder, *, study=HERE, parent_study=PARENT, check_budget=None):
    here = json.loads((study / "identity.json").read_bytes())
    parent, baseline = read_game(
        parent_study / day, DATES[day], here["parent"], here["parent_agent"]
    )
    now, candidate = read_game(
        folder, DATES[day], here["candidate"], here["candidate_agent"]
    )
    selected, control = read_game(
        PREVIOUS / (day + "-control-repeat"),
        DATES[day],
        here["selected"],
        here["selected_agent"],
    )
    assert all(
        parent[k] == now[k] == selected[k]
        for k in ("seed", "opening", "opening_layout")
    )
    rows = {r["frame"]: r for r in candidate}
    ev = json.loads((folder / "arrivals.json").read_bytes())
    changed = [
        prove(e, rows, folder, ev, check_budget) for e in ev if e["kind"] == "choice"
    ]
    return dict(
        parent_peak=parent["peak"],
        selected_peak=selected["peak"],
        candidate=now,
        first_parent_difference=first_change(baseline, candidate),
        first_selected_difference=first_change(control, candidate),
        choices=changed,
        completed_arrivals=sum(e["kind"] == "sample" for e in ev),
    )


def report(
    *, study=HERE, parent_study=PARENT, patch="arrivals.patch", check_budget=None
):
    ids = json.loads((study / "identity.json").read_bytes())
    assert sha256((study / patch).read_bytes()).hexdigest() == ids["patch"]

    def measured(day, folder):
        return evaluate(
            day,
            folder,
            study=study,
            parent_study=parent_study,
            check_budget=check_budget,
        )

    days = {d: dict(initial=measured(d, study / d)) for d in DATES}

    def passes(d, x):
        return (
            x["candidate"]["peak"] > 352
            if d == "april"
            else x["candidate"]["peak"] >= 1504
        )

    scores = all(passes(d, x["initial"]) for d, x in days.items())
    repeats = [
        d for d, x in days.items() if scores and x["initial"]["candidate"]["missing"]
    ]
    for d in days:
        path = study / (d + "-repeat")
        if path.is_dir():
            assert d in repeats
            days[d]["repeat"] = measured(d, path)
    release = scores and all(
        (d not in repeats or "repeat" in v)
        and passes(d, v.get("repeat", v["initial"]))
        and v.get("repeat", v["initial"])["candidate"]["clean"]
        for d, v in days.items()
    )
    return dict(
        dates=days,
        score_gate=scores,
        required_repeats=repeats,
        eligible_for_qualification=release,
    )


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
