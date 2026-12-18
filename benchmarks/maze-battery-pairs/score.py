"""Verify witnessed battery decisions, actual pickups, complete games and the selection criteria."""

import json
import sys
from collections import deque
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "maze-next-floor"
sys.path.insert(0, str(HERE.parent / "maze-long-crossings"))
from measure import (
    accepted,
    action,
    compare_visit,
    first_change,
    observed_crossing,
    optical,
    read_game,
)
from verify import ARROWS, first_moves, minimum

IDS = json.loads((HERE / "identity.json").read_bytes())
DATES = {"april": "2026-04-17", "september": "2026-09-16"}


def distances(room, start):
    found = {start: 0}
    pending = deque([start])
    while pending:
        p = pending.popleft()
        for offset in ARROWS.values():
            q = p + offset
            if (
                0 <= q < len(room)
                and abs(p % 30 - q % 30) <= 1
                and q not in found
                and room[q] not in "#>"
            ):
                found[q] = found[p] + 1
                pending.append(q)
    return found


def walk(rows, f):
    result = [rows[f]]
    while True:
        old = result[-1]
        nxt = rows.get(old["frame"] + 4)
        if (
            not nxt
            or not accepted(nxt, old)
            or not nxt.get("maze_tiles")
            or not nxt.get("hud")
        ):
            break
        if nxt["hud"]["floor"] != result[0]["hud"]["floor"]:
            break
        result.append(nxt)
    return result


def pickups(segment, targets):
    seen = []
    for old, new in zip(segment, segment[1:]):
        pos = new["maze_tiles"].index("@")
        h, k = old["hud"], new["hud"]
        if (
            pos in targets
            and old["maze_tiles"][pos] == "b"
            and k["battery"] == min(49, h["battery"] + 5)
            and k["nutrients"] == h["nutrients"]
        ):
            assert pos not in {p["cell"] for p in seen}
            seen.append(
                dict(
                    frame=new["frame"],
                    cell=pos,
                    charge=k["battery"],
                    photo=new["image_sha256"],
                )
            )
    return seen


def decisions(events):
    return [
        e
        for e in events
        if not e["before"] and e["targets"] and e["witness"] and e["result"]
    ]


def charge_summary(source):
    """Summarize an observed crossing with no ambiguous capped pickup."""
    change = 0
    minimum_start = 1
    ceiling = 50
    for old, new in zip(source, source[1:]):
        a, b = old["hud"]["battery"], new["hud"]["battery"]
        delta = b - a
        if max(a, b) >= 49 or delta not in (-1, 0, 5, 10):
            return None
        change += delta
        minimum_start = max(minimum_start, 1 - change)
        ceiling = min(49, ceiling + delta) if delta > 0 else ceiling + delta
        if ceiling <= 0:
            return None
    return change, minimum_start, ceiling


def ordinary_exit_forecast(source, starting):
    summary = charge_summary(source)
    if summary is None or not 1 <= starting <= 50:
        return None
    change, minimum_start, ceiling = summary
    return min(starting + change, ceiling) if starting >= minimum_start else None


def evidence(e, events, rows, folder, *, both=False):
    f = e["frame"]
    s, end = e["witness"]
    prior = observed_crossing(rows, s, end)
    assert s < end < f and prior
    old, row = rows[s], rows[f]
    assert e["food"] == row["hud"]["nutrients"] and e["charge"] == row["hud"]["battery"]
    assert (
        old["maze_tiles"] == row["maze_tiles"]
        and old["hud"]["floor"] == row["hud"]["floor"] == e["floor"]
    )
    assert rows[s - 4]["maze_tiles"] == rows[f - 4]["maze_tiles"] and action(
        rows[s - 4]
    ) == action(rows[f - 4])
    assert accepted(old, rows[s - 4]) and accepted(row, rows[f - 4])
    assert old["params"] == {"key": e["proposed"]} and old["tool"] == "press_key"
    assert (
        row["params"] == {"key": e["result"]}
        and row["tool"] == "press_key"
        and e["proposed"] != e["result"]
    )
    assert (
        prior[-1]["hud"]["battery"] < old["hud"]["battery"]
        and prior[-1]["hud"]["nutrients"] > old["hud"]["nutrients"]
    )
    board = row["maze_tiles"]
    p = board.index("@")
    charge = row["hud"]["battery"]
    near, far = e["targets"]
    d = distances(board, p)
    bats = [i for i, ch in enumerate(board) if ch == "b"]
    assert (
        board[near] == board[far] == "b"
        and d[near] <= charge
        and charge - d[near] + 11 <= 49
    )
    assert all(d[near] < d[b] for b in bats if b != near)
    assert (
        abs(near % 30 - far % 30) + abs(near // 30 - far // 30) == 1
        and d[far] == d[near] + 1
    )
    newdest = p + ARROWS[e["result"]]
    olddest = p + ARROWS[e["proposed"]]
    assert board[olddest] == "." and all(
        board[i] != "f" for i, n in d.items() if n == 1
    )
    ordinary_walks = distances(board, olddest)
    assert distances(board, newdest)[near] < d[near] < ordinary_walks[near]
    away_from_both = all(ordinary_walks[b] > d[b] for b in (near, far))
    if both:
        assert away_from_both
    balances = first_moves(board, charge)
    assert balances[e["result"]] == max(balances.values()) > balances[e["proposed"]]
    seg = walk(rows, f)
    crossed = observed_crossing(rows, f)
    got = pickups(seg, e["targets"])
    for hit in got:
        hit["original"] = optical(folder, rows[hit["frame"]])
    stop = next(
        (
            t["frame"]
            for t in events
            if t["frame"] > f and not t["before"] and t["targets"]
        ),
        None,
    )
    limit = seg[-1]["frame"] + 1 if stop is None else min(seg[-1]["frame"] + 1, stop)
    following = [
        dict(frame=t["frame"], ordinary=t["proposed"], issued=t["result"])
        for t in events
        if f < t["frame"] < limit and t["before"]
    ]
    return dict(
        frame=f,
        source=s,
        source_exit=end,
        floor=e["floor"],
        source_hud=old["hud"],
        source_exit_hud=prior[-1]["hud"],
        ordinary_exit_if_source_changes_repeat=ordinary_exit_forecast(prior, charge),
        next_room_minimum_using_stationary_pickups=minimum(prior[-1]["maze_tiles"]),
        incoming=row["hud"],
        ordinary=e["proposed"],
        chosen=e["result"],
        nearest_steps=d[near],
        walks_before=[d[near], d[far]],
        walks_after_ordinary_move=[ordinary_walks[near], ordinary_walks[far]],
        ordinary_moves_away_from_both=away_from_both,
        targets=e["targets"],
        stationary_by_first_move=balances,
        source_picture=old["image_sha256"],
        source_original=optical(folder, old),
        picture=row["image_sha256"],
        original=optical(folder, row),
        pickups_before_exit=got,
        subsequent_pair_decisions=following,
        actual_exit=(
            dict(
                frame=crossed[-1]["frame"],
                **crossed[-1]["hud"],
                picture=crossed[-1]["image_sha256"],
                original=optical(folder, crossed[-1]),
            )
            if crossed
            else None
        ),
    )


def later_floors(rows, start, end):
    entries = {}
    for f, row in rows.items():
        hud = row.get("hud")
        if start <= f < end and row.get("maze_tiles") and hud and hud["battery"] > 0:
            entries.setdefault(hud["floor"], row)
    return entries


def compare_attempt(now, selected, current, control, frame, matched):
    ordinal = matched["attempt"]
    a, b = now["attempts"][ordinal - 1], selected["attempts"][ordinal - 1]
    af = later_floors(current, frame, a["depleted_frame"] or 12000)
    bf = later_floors(control, matched["parent_frame"], b["depleted_frame"] or 12000)
    floors = []
    for number in sorted(af.keys() | bf.keys()):
        x, y = af.get(number), bf.get(number)
        floors.append(
            dict(
                floor=number,
                trial=dict(frame=x["frame"], action=action(x), **x["hud"])
                if x
                else None,
                selected=dict(frame=y["frame"], action=action(y), **y["hud"])
                if y
                else None,
                same_visible_tiles=x["maze_tiles"] == y["maze_tiles"]
                if x and y
                else None,
                same_stationary_layout=(
                    x["maze_tiles"].replace("f", ".")
                    == y["maze_tiles"].replace("f", ".")
                    if x and y
                    else None
                ),
            )
        )
    return dict(
        ordinal=ordinal, trial_peak=a["peak"], selected_peak=b["peak"], floors=floors
    )


def read_day(name, folder):
    ids = json.loads((folder.parent / "identity.json").read_bytes())
    parent, controls = read_game(
        PREVIOUS / (name + "-control-repeat"),
        DATES[name],
        IDS["parent"],
        IDS["parent_agent"],
    )
    now, turns = read_game(
        folder, DATES[name], ids["candidate"], ids["candidate_agent"]
    )
    assert all(parent[k] == now[k] for k in ("seed", "opening", "opening_layout"))
    rows = {r["frame"]: r for r in turns}
    ref = {r["frame"]: r for r in controls}
    ev = json.loads((folder / "pairs.json").read_bytes())
    for e in ev:
        r = rows[e["frame"]]
        assert r["tool"] == "press_key" and r["params"] == {
            "key": e["result"] or e["proposed"]
        }
    starts = []
    for e in decisions(ev):
        step = evidence(e, ev, rows, folder, both=folder.parent.name == "both")
        step["selected_at_same_visit"] = compare_visit(
            e["frame"], now, rows, parent, ref
        )
        if step["selected_at_same_visit"]:
            step["later_on_this_attempt"] = compare_attempt(
                now, parent, rows, ref, e["frame"], step["selected_at_same_visit"]
            )
        starts.append(step)
    return dict(
        selected=parent["peak"],
        selected_steps=parent["steps"],
        selected_missing=parent["missing"],
        candidate=now,
        first_change=first_change(controls, turns),
        missing=sorted(set(range(4, 12000, 4)) - rows.keys()),
        redirects=starts,
        physical_choices=sum(not e["before"] for e in ev),
    )


def scores(study=HERE):
    corrected = study.name == "both"
    ids = json.loads((study / "identity.json").read_bytes())
    if corrected:
        assert ids["parent"] == IDS["candidate"] and ids["selected"] == IDS["parent"]
    patch = "both.patch" if corrected else "pairs.patch"
    assert sha256((study / patch).read_bytes()).hexdigest() == ids["patch"]
    dates = {n: dict(initial=read_day(n, study / n)) for n in DATES}

    def passes(n, data):
        return (
            data["candidate"]["peak"] > 352
            if n == "april"
            else data["candidate"]["peak"] >= 1504
        )

    passed = all(passes(n, d["initial"]) for n, d in dates.items())
    repeats = [n for n, d in dates.items() if passed and d["initial"]["missing"]]
    for n, d in dates.items():
        if (study / (n + "-repeat")).exists():
            assert n in repeats
            d["repeat"] = read_day(n, study / (n + "-repeat"))
    eligible = passed and all(
        (n not in repeats or "repeat" in d)
        and passes(n, d.get("repeat", d["initial"]))
        and d.get("repeat", d["initial"])["candidate"]["clean"]
        for n, d in dates.items()
    )
    return dict(
        dates=dates,
        score_gate=passed,
        required_repeats=repeats,
        checked_both_distances=corrected,
        eligible=eligible,
    )


if __name__ == "__main__":
    study = HERE
    if "--both" in sys.argv:
        sys.argv.remove("--both")
        study = HERE / "both"
    if len(sys.argv) > 1:
        name = sys.argv[1]
        data = read_day(name.split("-")[0], study / name)
    else:
        data = scores(study)
    print(json.dumps(data, indent=2))
