"""Reconcile each resumed route with both pictured visits, input receipts and the full-game scores."""

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-long-crossings"
sys.path.insert(0, str(PARENT))
from measure import (
    action,
    accepted,
    compare_visit,
    first_change,
    observed_crossing,
    optical,
    read_game,
)
from verify import first_moves

IDS = json.loads((HERE / "identity.json").read_bytes())
DAYS = {"april": "2026-04-17", "september": "2026-09-16"}


def matching_sources(event, tape, rows):
    found = []
    f = event["frame"]
    for source in range(event["paused_source"] + 12, event["source_end"], 4):
        for offset in (-12, -8, -4, 0):
            step = tape[source + offset]
            old, now = rows[source + offset], rows[f + offset]
            hud = now["hud"]
            if old["maze_tiles"] != now["maze_tiles"] or (
                step["floor"],
                step["charge"],
                step["food"],
            ) != (hud["floor"], hud["battery"], hud["nutrients"]):
                break
            if offset and action(old) != action(now):
                break
        else:
            found.append(source)
    return found


def finish(e, rows, events, folder):
    f, s, end = e["frame"], e["source"], e["source_end"]
    start = rows[f]
    origin = next(
        t
        for t in reversed(events)
        if t["kind"] == "begin"
        and t["frame"] < f
        and t["plan"][0]["frame"] <= e["paused_source"] <= s
        and t["plan"][-1]["frame"] == end
    )
    tape = {p["frame"]: p for p in origin["plan"]}
    pause = next(
        t
        for t in reversed(events)
        if t["kind"] == "follow"
        and origin["frame"] < t["frame"] < f
        and t["expected_source"] == e["paused_source"]
        and t["tool"] == "skip"
        and t["remaining_after"] == 0
    )
    assert tape[e["paused_source"]]["key"].startswith("Arrow")
    assert pause["frame"] in rows and action(rows[pause["frame"]]) == ["skip", {}]
    for k in range(pause["frame"] + 4, f + 1, 4):
        assert (
            accepted(rows[k], rows[k - 4])
            and rows[k]["hud"]["floor"] == e["floor"]
            and rows[k]["hud"]["nutrients"] == e["food"]
        )
    assert e["food"] == tape[end]["food"] and e["promised"] == tape[end]["charge"]
    sources = matching_sources(e, tape, rows)
    assert s in sources
    for offset in range(-12, 1, 4):
        old, new, want = rows[s + offset], rows[f + offset], tape[s + offset]
        assert old["maze_tiles"] == new["maze_tiles"] and len(new["maze_tiles"]) == 600
        assert (want["floor"], want["charge"], want["food"]) == (
            new["hud"]["floor"],
            new["hud"]["battery"],
            new["hud"]["nutrients"],
        )
        if offset:
            assert action(old) == action(new)
            assert accepted(rows[s + offset + 4], old) and accepted(
                rows[f + offset + 4], new
            )
    assert e["key"] == tape[s]["key"] and action(start) == [
        "press_key",
        {"key": e["key"]},
    ]
    room = start["maze_tiles"]
    charge = start["hud"]["battery"]
    budgets = first_moves(room, charge)
    assert budgets[e["proposed"]] < e["promised"] <= budgets[e["key"]]
    assert e["controls"] == [tape[k]["key"] for k in range(s, end + 1, 4)]
    assert e["controls"][-1] is None
    for k in range(s, end, 4):
        ctrl = tape[k]["key"]
        assert action(rows[k]) == (
            ["skip", {}] if ctrl == "skip" else ["press_key", {"key": ctrl}]
        )
        assert accepted(rows[k + 4], rows[k])
    same = 0
    for k in range(s, end + 1, 4):
        current = rows.get(f + k - s)
        old = rows[k]
        w = tape[k]
        if (
            current is None
            or old["maze_tiles"] != current.get("maze_tiles")
            or not current.get("hud")
        ):
            break
        h = current["hud"]
        if (h["floor"], h["battery"], h["nutrients"]) != (
            w["floor"],
            w["charge"],
            w["food"],
        ):
            break
        if k != s and not accepted(current, rows[f + k - s - 4]):
            break
        if k < end and action(old) != action(current):
            break
        same += 1
    actual = observed_crossing(rows, f)
    return dict(
        frame=f,
        source=s,
        source_end=end,
        origin=origin["frame"],
        paused_at=pause["frame"],
        matching_source_frames=sources,
        floor=e["floor"],
        proposed=e["proposed"],
        chosen=e["key"],
        incoming_charge=charge,
        source_charge=rows[s]["hud"]["battery"],
        expected_exit=e["promised"],
        stationary_by_first_move=budgets,
        source_controls=e["controls"][:-1],
        matching_continuation_pictures=same,
        completed_as_witnessed=same == len(e["controls"]),
        fork_picture=start["image_sha256"],
        original_fork=optical(folder, start),
        original_earlier_fork=optical(folder, rows[s]),
        actual_exit=(
            dict(
                frame=actual[-1]["frame"],
                **actual[-1]["hud"],
                picture=actual[-1]["image_sha256"],
                original=optical(folder, actual[-1]),
            )
            if actual
            else None
        ),
    )


def checkpoints(name, folder, parent, selected):
    packed, turns = read_game(
        folder, DAYS[name], IDS["candidate"], IDS["candidate_agent"]
    )
    assert all(
        packed[k] == parent[0][k] == selected[0][k]
        for k in ("seed", "opening", "opening_layout")
    )
    rows = {r["frame"]: r for r in turns}
    prior = {r["frame"]: r for r in parent[1]}
    harvest = json.loads((folder / "harvest.json").read_bytes())
    for e in harvest:
        if e["kind"] == "follow":
            assert action(e) == action(rows[e["frame"]])
    reported = []
    for e in json.loads((folder / "finish.json").read_bytes()):
        r = finish(e, rows, harvest, folder)
        r["parent_at_same_visit"] = compare_visit(
            e["frame"], packed, rows, parent[0], prior
        )
        reported.append(r)
    return dict(
        candidate=packed,
        missing_frames=sorted(set(range(4, 12000, 4)) - rows.keys()),
        finishes=reported,
        vs_parent=first_change(parent[1], turns),
        vs_selected=first_change(selected[1], turns),
    )


def references(name):
    parent = read_game(PARENT / name, DAYS[name], IDS["parent"], IDS["parent_agent"])
    selected = read_game(
        HERE.parent / "maze-next-floor" / (name + "-control-repeat"),
        DAYS[name],
        IDS["selected"],
        IDS["selected_agent"],
    )
    return parent, selected


def met(name, r):
    return (
        r["candidate"]["peak"] > 352
        if name == "april"
        else r["candidate"]["peak"] >= 1504
    )


def scores():
    assert sha256((HERE / "finish.patch").read_bytes()).hexdigest() == IDS["patch"]
    dates = {}
    for n in DAYS:
        p, c = references(n)
        dates[n] = dict(
            selected_peak=c[0]["peak"],
            parent_peak=p[0]["peak"],
            initial=checkpoints(n, HERE / n, p, c),
        )
    passed = all(met(n, d["initial"]) for n, d in dates.items())
    repeats = [n for n, d in dates.items() if passed and d["initial"]["missing_frames"]]
    for n in DAYS:
        run = HERE / (n + "-repeat")
        if run.is_dir():
            assert n in repeats
            dates[n]["repeat"] = checkpoints(n, run, *references(n))
    eligible = passed and all(
        (n not in repeats or "repeat" in d)
        and met(n, d.get("repeat", d["initial"]))
        and d.get("repeat", d["initial"])["candidate"]["clean"]
        for n, d in dates.items()
    )
    return dict(
        dates=dates,
        initial_score_gate=passed,
        required_repeats=repeats,
        eligible_for_qualification=eligible,
    )


if __name__ == "__main__":
    result = (
        checkpoints(sys.argv[1], HERE / sys.argv[1], *references(sys.argv[1]))
        if sys.argv[1:]
        else scores()
    )
    print(json.dumps(result, indent=2))
