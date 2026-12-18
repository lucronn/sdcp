"""Verify the notebook, controls, route outcomes and pictured scores from the two full games."""

import json
import sys
from hashlib import sha256
from itertools import groupby
from pathlib import Path

HERE = Path(__file__).resolve().parent
PARENT = HERE.parent / "maze-harvest-memory"
CONTROLS = HERE.parent / "maze-next-floor"
sys.path.insert(0, str(PARENT))
from results import accepted, action, first_change, optical, read_game, replay

DAYS = {"april": "2026-04-17", "september": "2026-09-16"}
IDS = json.loads((HERE / "identity.json").read_bytes())


def observed_crossing(rows, start, end=None):
    first = rows[start]
    floor = first["hud"]["floor"]
    segment = [first]
    last = first
    while end is None or last["frame"] < end:
        next_row = rows.get(last["frame"] + 4)
        if (
            next_row is None
            or not next_row.get("maze_tiles")
            or not next_row.get("hud")
        ):
            return None
        if not accepted(next_row, last):
            return None
        segment.append(next_row)
        last = next_row
        level = last["hud"]["floor"]
        if level == floor + 1:
            break
        if level != floor or last["hud"]["battery"] <= 0:
            return None
    if last["hud"]["floor"] != floor + 1 or (end is not None and last["frame"] != end):
        return None
    return segment


def crossing_outcome(rows, old_start, old_end, new_start, folder):
    old = observed_crossing(rows, old_start, old_end)
    new = observed_crossing(rows, new_start)
    if old is None or new is None:
        return None

    def choices(segment):
        return [action(row) for row in segment[:-1] if row["tool"] != "skip"]

    def pictured_changes(segment):
        initial = segment[0]["hud"]
        states = (
            (
                r["maze_tiles"],
                r["hud"]["floor"],
                r["hud"]["battery"] - initial["battery"],
                r["hud"]["nutrients"] - initial["nutrients"],
            )
            for r in segment
        )
        return [key for key, _ in groupby(states)]

    a, b = choices(old), choices(new)
    x, y = pictured_changes(old), pictured_changes(new)
    last = new[-1]
    return dict(
        exit_frame=last["frame"],
        actual_exit=last["hud"],
        source_decisions=len(old) - 1,
        return_decisions=len(new) - 1,
        source_arrows=len(a),
        return_arrows=len(b),
        same_arrows=a == b,
        source_distinct_successive_states=len(x),
        return_distinct_successive_states=len(y),
        same_successive_pictured_states=x == y,
        original_exit_picture=optical(folder, last),
    )


def route_reports(events, turns, folder, reference=None):
    rows = {r["frame"]: r for r in turns}
    prior = {r["frame"]: r for r in reference or []}
    follow = {e["frame"]: e for e in events if e["kind"] == "follow"}
    for f, e in follow.items():
        assert action(e) == action(rows[f])
    out = []
    for e in (e for e in events if e["kind"] == "begin"):
        f = e["frame"]
        route = replay(e, follow, rows, folder)
        if (
            not route["completed"]
            and f + 4 * route["matched_observations"] > turns[-1]["frame"]
        ):
            route["stopped"] = "practice ended before the next observation"
        old_start = route["source_frame"]
        row = rows[f]
        assert action(row) == ["press_key", {"key": route["first_action"]}]
        route["floor"] = row["hud"]["floor"]
        route["start_nutrients"] = row["hud"]["nutrients"]
        route["original_return_picture"] = optical(folder, row)
        route["original_earlier_picture"] = optical(folder, rows[old_start])
        if route["completed"]:
            exit_row = rows[route["exit_frame"]]
            route["exit_nutrients"] = exit_row["hud"]["nutrients"]
            route["original_exit_picture"] = optical(folder, exit_row)
            route["exit_picture"] = exit_row["image_sha256"]
        route["picture"] = row["image_sha256"]
        route["earlier_unmoved_consecutive_arrows"] = [
            (p["frame"] - old_start) // 4
            for p in e["plan"][1:-1]
            if rows[p["frame"]]["tool"] == rows[p["frame"] - 4]["tool"] == "press_key"
            and rows[p["frame"]]["maze_tiles"] == rows[p["frame"] - 4]["maze_tiles"]
            and rows[p["frame"]]["hud"] == rows[p["frame"] - 4]["hud"]
        ]
        route["observed_crossing"] = crossing_outcome(
            rows, old_start, e["plan"][-1]["frame"], f, folder
        )
        if not route["completed"]:
            n = route["matched_observations"]
            observed = rows.get(f + 4 * n)
            if observed is not None and n < len(e["plan"]):
                earlier = rows[e["plan"][n]["frame"]]
                route["first_difference"] = dict(
                    frame=observed["frame"],
                    source_frame=earlier["frame"],
                    source_action=action(earlier),
                    actual_action=action(observed),
                    same_board=earlier.get("maze_tiles") == observed.get("maze_tiles"),
                    image=observed["image_sha256"],
                    original_picture=optical(folder, observed),
                )
        alt = prior.get(f)
        if (
            alt
            and alt.get("maze_tiles") == row["maze_tiles"]
            and alt.get("hud") == row["hud"]
        ):
            route["parent_at_same_frame"] = action(alt)
        out.append(route)
    return out


def compare_visit(f, summary, rows, parent, prior):
    attempts = summary["attempts"]
    idx = max(i for i, a in enumerate(attempts) if a["start_frame"] <= f)
    if idx >= len(parent["attempts"]):
        return None
    p = parent["attempts"][idx]["start_frame"] + f - attempts[idx]["start_frame"]
    if not all(p - d in prior and f - d in rows for d in (0, 4)):
        return None
    for d in (0, 4):
        a, b = rows[f - d], prior[p - d]
        if not a.get("maze_tiles") or (a["maze_tiles"], a["hud"]) != (
            b.get("maze_tiles"),
            b.get("hud"),
        ):
            return None
    if action(rows[f - 4]) != action(prior[p - 4]):
        return None
    seg = observed_crossing(prior, p)
    if seg is None:
        return None
    return dict(
        attempt=idx + 1,
        parent_frame=p,
        parent_first=action(prior[p]),
        parent_exit=seg[-1]["hud"],
        candidate_first=action(rows[f]),
        parent_exit_frame=seg[-1]["frame"],
    )


def game(name, folder, reference):
    day = DAYS[name]
    summary, turns = read_game(folder, day, IDS["candidate"], IDS["candidate_agent"])
    control, cs, parent, ps = reference
    assert all(
        summary[k] == control[k] == parent[k]
        for k in ("seed", "opening", "opening_layout")
    )
    trace = json.loads((folder / "harvest.json").read_bytes())
    missing = sorted(set(range(4, 12000, 4)).difference(r["frame"] for r in turns))
    assert len(missing) == summary["missing"]
    routes = route_reports(trace, turns, folder, ps)
    rows = {r["frame"]: r for r in turns}
    prior = {r["frame"]: r for r in ps}
    for entry in routes:
        entry["parent_on_matched_attempt"] = compare_visit(
            entry["frame"], summary, rows, parent, prior
        )
    report = dict(
        candidate=summary,
        missing_frames=missing,
        vs_selected=first_change(cs, turns),
        vs_parent=first_change(ps, turns),
        routes=routes,
    )
    if name == "september":
        ancestor_ids = json.loads((CONTROLS / "identity.json").read_bytes())
        ancestor, other = read_game(
            CONTROLS / "september-trial",
            day,
            ancestor_ids["candidate"],
            ancestor_ids["candidate_agent"],
        )
        assert (
            ancestor["seed"] == summary["seed"]
            and ancestor["opening"] == summary["opening"]
        )
        report["earlier_reserve_peak"] = ancestor["peak"]
        report["vs_earlier_reserve"] = first_change(other, turns)
    return report


def read_controls(name):
    day = DAYS[name]
    selected, cs = read_game(
        CONTROLS / (name + "-control-repeat"),
        day,
        IDS["selected"],
        IDS["selected_agent"],
    )
    parent, ps = read_game(PARENT / name, day, IDS["parent"], IDS["parent_agent"])
    return selected, cs, parent, ps


def meets(name, a):
    return (
        a["candidate"]["peak"] > 352
        if name == "april"
        else a["candidate"]["peak"] >= 1504
    )


def scores():
    assert sha256((HERE / "longer.patch").read_bytes()).hexdigest() == IDS["patch"]
    data = {}
    for n in DAYS:
        refs = read_controls(n)
        data[n] = dict(
            selected_peak=refs[0]["peak"],
            parent_peak=refs[2]["peak"],
            initial=game(n, HERE / n, refs),
        )
    score_gate = all(meets(n, x["initial"]) for n, x in data.items())
    repeats = [
        n for n, x in data.items() if score_gate and x["initial"]["missing_frames"]
    ]
    for n in DAYS:
        repeat = HERE / (n + "-repeat")
        if repeat.is_dir():
            assert n in repeats
            data[n]["repeat"] = game(n, repeat, read_controls(n))
    qualifying = score_gate and all(
        (n not in repeats or "repeat" in x)
        and meets(n, x.get("repeat", x["initial"]))
        and x.get("repeat", x["initial"])["candidate"]["clean"]
        for n, x in data.items()
    )
    return dict(
        dates=data,
        initial_score_gate=score_gate,
        required_repeats=repeats,
        eligible_for_cross_host_qualification=qualifying,
    )


if __name__ == "__main__":
    if sys.argv[1:]:
        name = sys.argv[1]
        report = game(name, HERE / name, read_controls(name))
    else:
        report = scores()
    print(json.dumps(report, indent=2))
