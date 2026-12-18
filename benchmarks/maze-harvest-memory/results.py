"""Read the score pictures and check each remembered route against both actual visits."""

import json
import sys
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "maze-next-floor"
sys.path.insert(0, str(PREVIOUS))
# compare also imports the independent maze pixel reader and the receipt checker.
from compare import accepted, action, read_game, read_picture

DATES = {"april": "2026-04-17", "september": "2026-09-16"}


def optical(folder, row):
    image = folder / "pictures" / (row["image_sha256"] + ".jpg")
    if not image.is_file():
        return False
    assert sha256(image.read_bytes()).hexdigest() == row["image_sha256"]
    layout, hud = read_picture(image)
    assert layout == row["maze_tiles"] and hud == row["hud"]
    return True


def first_change(controls, trial):
    for i, (x, y) in enumerate(zip(controls, trial)):
        if (x["frame"], x["image_sha256"]) != (y["frame"], y["image_sha256"]):
            result = dict(common=i, first_unmatched_frames=[x["frame"], y["frame"]])
            references = {r["frame"]: r for r in controls[i:]}
            for new in trial[i:]:
                previous = references.get(new["frame"])
                if previous is None:
                    continue
                result["next_shared_frame"] = dict(
                    frame=new["frame"],
                    same_jpeg=previous["image_sha256"] == new["image_sha256"],
                    prior_counters=previous.get("hud"),
                    candidate_counters=new.get("hud"),
                    prior_action=action(previous),
                    candidate_action=action(new),
                )
                break
            return result
        if action(x) != action(y):
            return dict(
                common=i,
                frame=y["frame"],
                picture=y["image_sha256"],
                prior=action(x),
                candidate=action(y),
                candidate_ack=accepted(trial[i + 1], y) if i + 1 < len(trial) else None,
                prior_ack=accepted(controls[i + 1], x)
                if i + 1 < len(controls)
                else None,
            )
    return dict(
        common=min(len(controls), len(trial)), equal_length=len(controls) == len(trial)
    )


def replay(event, follow, rows, folder):
    f = event["frame"]
    plan = event["plan"]
    source = rows[plan[0]["frame"]]
    now = rows[f]
    assert plan[-1]["key"] is None and plan[0]["key"] in (
        "ArrowDown",
        "ArrowUp",
        "ArrowRight",
        "ArrowLeft",
    )
    assert (
        plan[-1]["frame"] < f
        and plan[-1]["floor"] == plan[0]["floor"] + 1
        and plan[-1]["food"] > plan[0]["food"]
    )
    assert plan[-1]["charge"] > event["budget"]
    assert [p["frame"] for p in plan] == list(
        range(plan[0]["frame"], plan[-1]["frame"] + 1, 4)
    )
    assert all(
        accepted(rows[q["frame"]], rows[p["frame"]]) for p, q in zip(plan, plan[1:])
    )
    assert all(
        action(rows[p["frame"]])
        == (["skip", {}] if p["key"] == "skip" else ["press_key", {"key": p["key"]}])
        for p in plan[:-1]
    )
    before_new, before_old = rows[f - 4], rows[plan[0]["frame"] - 4]
    assert accepted(now, before_new) and accepted(source, before_old)
    preceding_match = bool(
        before_new.get("maze_tiles")
        and before_new["maze_tiles"] == before_old.get("maze_tiles")
        and action(before_new) == action(before_old)
    )
    old_hud = source.get("hud") or {}
    new_hud = now.get("hud") or {}
    dc = new_hud["battery"] - old_hud["battery"]
    dn = new_hud["nutrients"] - old_hud["nutrients"]
    outcome = dict(
        frame=f,
        source_frame=plan[0]["frame"],
        steps=len(plan) - 1,
        budget=event["budget"],
        start_charge=plan[0]["charge"],
        projected_exit=plan[-1]["charge"],
        prior_exit_charge=rows[plan[-1]["frame"]]["hud"]["battery"],
        preceding_grid_and_reply_match=preceding_match,
        first_action=plan[0]["key"],
    )
    checked = []
    for i, p in enumerate(plan):
        target = f + 4 * i
        old = rows[p["frame"]]
        new = rows.get(target)
        h = old.get("hud") or {}
        if (
            h.get("battery") is None
            or h["battery"] + dc != p["charge"]
            or h["nutrients"] + dn != p["food"]
            or h["floor"] != p["floor"]
        ):
            outcome["stopped"] = "earlier balance unavailable or different"
            break
        if new is None:
            outcome["stopped"] = "decision missing"
            break
        if i and not accepted(new, rows[target - 4]):
            outcome["stopped"] = "receipt changed"
            break
        if i and (
            target not in follow or follow[target]["expected_source"] != p["frame"]
        ):
            outcome["stopped"] = "route already released"
            break
        if not old.get("maze_tiles") or old["maze_tiles"] != new.get("maze_tiles"):
            outcome["stopped"] = "pictured grid changed or unavailable"
            break
        hud = new.get("hud") or {}
        if (hud.get("floor"), hud.get("battery"), hud.get("nutrients")) != (
            p["floor"],
            p["charge"],
            p["food"],
        ):
            outcome["stopped"] = "pictured balance changed"
            break
        if p["key"] is not None and action(old) != action(new):
            outcome["stopped"] = "issued control changed"
            break
        checked.append(target)
    outcome["matched_observations"] = len(checked)
    outcome["completed"] = len(checked) == len(plan) and preceding_match
    if outcome["completed"]:
        outcome["exit_frame"] = checked[-1]
        outcome["actual_exit_charge"] = rows[checked[-1]]["hud"]["battery"]
    if folder is not None and source.get("maze_tiles") and now.get("maze_tiles"):
        outcome["original_source_and_return_pictures"] = optical(
            folder, source
        ) and optical(folder, now)
    return outcome


def second_attempt(summary, turns):
    attempt = summary["attempts"][1]
    stop = summary["attempts"][2]["start_frame"]
    rows = [r for r in turns if attempt["start_frame"] <= r["frame"] < stop]
    entries = {}
    for row in rows:
        hud = row.get("hud")
        if hud:
            entries.setdefault(hud["floor"], dict(frame=row["frame"], **hud))
    return rows, dict(peak=attempt["peak"], deepest=attempt["deepest"], entries=entries)


def april_detours(selected, previous, candidate):
    prior_rows, a = second_attempt(*selected)
    _, b = second_attempt(*previous)
    new_rows, c = second_attempt(*candidate)
    start = c["entries"][8]["frame"]
    assert start == a["entries"][8]["frame"]
    selected_room = [r for r in prior_rows if r["frame"] >= start]
    candidate_room = [r for r in new_rows if r["frame"] >= start]
    change = first_change(selected_room, candidate_room)
    assert change.get("frame") and change["prior_ack"] and change["candidate_ack"]
    common = next(r for r in candidate_room if r["frame"] == change["frame"])
    assert common["hud"]["floor"] == 8
    return dict(
        selected=a,
        previous_trial=b,
        candidate=c,
        first_floor_eight_change=change,
        counters_at_change=common["hud"],
    )


def third_attempt(selected, candidate):
    """Locate the first different reply after the third opening and its earlier route."""
    summaries, games = zip(selected, candidate)
    by_frame = [{r["frame"]: r for r in game} for game in games]
    starts = [s["attempts"][2]["start_frame"] for s in summaries]
    for offset in range(0, summaries[0]["attempts"][3]["start_frame"] - starts[0], 4):
        x, y = [rows[start + offset] for rows, start in zip(by_frame, starts)]
        assert (x.get("maze_tiles"), x.get("hud")) == (
            y.get("maze_tiles"),
            y.get("hud"),
        )
        if offset:
            assert all(
                accepted(rows[start + offset], rows[start + offset - 4])
                for rows, start in zip(by_frame, starts)
            )
        if action(x) != action(y):
            break
    else:
        raise ValueError("Third attempt has no witnessed difference")
    selected_rows, rows = by_frame
    s, f = x["frame"], y["frame"]
    board = y["maze_tiles"]
    floor = y["hud"]["floor"]
    [prior] = [
        old
        for old, r in rows.items()
        if 4 < old < f
        and r.get("maze_tiles") == board
        and r.get("hud", {}).get("floor") == floor
        and old - 4 in rows
        and rows[old - 4].get("maze_tiles") == rows[f - 4].get("maze_tiles")
        and action(rows[old - 4]) == action(rows[f - 4])
    ]

    def exit_frame(ledger, begin):
        return next(
            t
            for t, r in ledger.items()
            if t > begin and (r.get("hud") or {}).get("floor") == floor + 1
        )

    earlier_exit, later_exit = exit_frame(rows, prior), exit_frame(rows, f)
    selected_exit = exit_frame(selected_rows, s)
    assert earlier_exit - prior == selected_exit - s
    shift = y["hud"]["battery"] - rows[prior]["hud"]["battery"]
    food_shift = y["hud"]["nutrients"] - rows[prior]["hud"]["nutrients"]
    for n in range(0, earlier_exit - prior + 1, 4):
        old, later = rows[prior + n], selected_rows[s + n]
        assert (
            old["maze_tiles"] == later["maze_tiles"]
            and old["hud"]["floor"] == later["hud"]["floor"]
        )
        assert old["hud"]["battery"] + shift == later["hud"]["battery"]
        assert old["hud"]["nutrients"] + food_shift == later["hud"]["nutrients"]
        if n < earlier_exit - prior:
            assert action(old) == action(later)
            assert accepted(rows[prior + n + 4], old) and accepted(
                selected_rows[s + n + 4], later
            )
    assert accepted(rows[f + 4], y)
    assert all(accepted(rows[n + 4], rows[n]) for n in range(f, later_exit, 4))
    return dict(
        equal_opening_controls=offset // 4,
        floor=floor,
        candidate_frame=f,
        selected_frame=s,
        candidate_action=action(y),
        selected_action=action(x),
        shared_counters=y["hud"],
        earlier_candidate_frame=prior,
        earlier_candidate_start=rows[prior]["hud"],
        earlier_candidate_exit=rows[earlier_exit]["hud"],
        earlier_controls=(earlier_exit - prior) // 4,
        selected_exit=selected_rows[selected_exit]["hud"],
        candidate_exit=rows[later_exit]["hud"],
        selected_peak=summaries[0]["attempts"][2]["peak"],
        candidate_peak=summaries[1]["attempts"][2]["peak"],
    )


def audit(name, folder):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((HERE / "harvest.patch").read_bytes()).hexdigest() == ids["patch"]
    day = DATES[name]
    selected_root = PREVIOUS / (name + "-control-repeat")
    prior_root = PREVIOUS / (name + "-trial")
    a, sa = read_game(selected_root, day, ids["selected"], ids["selected_agent"])
    b, sb = read_game(prior_root, day, ids["parent"], ids["parent_agent"])
    c, sc = read_game(folder, day, ids["candidate"], ids["candidate_agent"])
    assert all(a[k] == b[k] == c[k] for k in ("seed", "opening", "opening_layout"))
    events = json.loads((folder / "harvest.json").read_bytes())
    follow = {r["frame"]: r for r in events if r["kind"] == "follow"}
    rows = {t["frame"]: t for t in sc}
    for f, r in follow.items():
        assert r["tool"] == rows[f]["tool"] and r["params"] == rows[f]["params"]
    starts = [r for r in events if r["kind"] == "begin"]
    plans = [replay(r, follow, rows, folder) for r in starts]
    report = dict(
        date=day,
        selected_peak=a["peak"],
        previous_trial_peak=b["peak"],
        candidate=c,
        candidate_missing_frames=sorted(set(range(4, 12000, 4)).difference(rows)),
        vs_selected=first_change(sa, sc),
        vs_previous_trial=first_change(sb, sc),
        recalled=plans,
        selected_missing=a["missing"],
        previous_trial_missing=b["missing"],
    )
    if name == "april":
        report["second_attempt"] = april_detours((a, sa), (b, sb), (c, sc))
        report["third_attempt"] = third_attempt((a, sa), (c, sc))
    return report


def result():
    data = {name: audit(name, HERE / name) for name in DATES}
    data["score_gate"] = (
        data["april"]["candidate"]["peak"] > 352
        and data["september"]["candidate"]["peak"] >= 1504
    )
    data["delivery_gate"] = all(data[n]["candidate"]["clean"] for n in DATES)
    return data


if __name__ == "__main__":
    print(
        json.dumps(
            audit(sys.argv[1], HERE / sys.argv[1]) if sys.argv[1:] else result(),
            indent=2,
        )
    )
