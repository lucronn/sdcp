"""Follow the first changed battery route while both original game histories still match."""

from hashlib import sha256
import json
from pathlib import Path
import sys

from routes import ARROWS, accepted, neighbors

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "maze-next-floor"))
from compare import action, read_game, read_picture
from first_refill import first_reward, outcome

DATES = {"april": "2026-04-17", "september": "2026-09-16", "july": "2026-07-23"}


def opening(row):
    return dict(frame=row["frame"], hud=row["hud"], picture=row["image_sha256"])


def check_photo(row, pictures):
    path = pictures / (row["image_sha256"] + ".jpg")
    assert sha256(path.read_bytes()).hexdigest() == row["image_sha256"]
    cells, hud = read_picture(path)
    assert (cells, hud) == (row["maze_tiles"], row["hud"])


def crossing(rows, start):
    source = rows[start]
    layout, hud = source["maze_tiles"], source["hud"]
    player, stairs = layout.index("@"), layout.index(">")
    path, commands = [player], []
    observed = [player]
    for frame in range(start + 4, max(rows) + 1, 4):
        previous, row = rows.get(frame - 4), rows.get(frame)
        if row is None or previous is None or not accepted(row, previous):
            return None
        if previous["tool"] == "press_key":
            key = previous["params"].get("key")
            if key not in ARROWS:
                return None
            dest = dict(neighbors(player)).get(key)
            if dest is None or layout[dest] == "#":
                return None
            player = dest
            commands.append(key)
            path.append(player)
        elif previous["tool"] != "skip":
            return None
        state, board = row.get("hud"), row.get("maze_tiles")
        if not state or not board or state["battery"] <= 0:
            return None
        if state["floor"] == hud["floor"] + 1:
            if path[-1] != stairs or observed + [stairs] != path:
                return None
            return dict(
                start=opening(source),
                arrival=opening(row),
                arrows=commands,
                cells=path,
                battery_tiles_entered=sorted({p for p in path[1:] if layout[p] == "b"}),
                elapsed_game_s=(frame - start) / 20,
            )
        if state["floor"] != hud["floor"]:
            return None
        seen = board.index("@")
        if seen != observed[-1]:
            observed.append(seen)
    return None


def until_next_fork(left, right, old, new, pictures):
    first_common = None
    matching = identical_pictures = identical_only = 0
    while old in left and new in right:
        a, b = left[old], right[new]
        same_picture = a["image_sha256"] == b["image_sha256"]
        complete = all(r.get("maze_tiles") and r.get("hud") for r in (a, b))
        if not complete and not same_picture:
            reason = "incomplete optical reading"
            break
        if complete and (a["maze_tiles"], a["hud"]) != (b["maze_tiles"], b["hud"]):
            reason = "different visible state"
            break
        if action(a) != action(b):
            reason = "different control on the same visible state"
            break
        if (
            first_common is None
            and same_picture
            and complete
            and (pictures / (b["image_sha256"] + ".jpg")).exists()
        ):
            check_photo(b, pictures)
            first_common = dict(
                selected_frame=old, trial_frame=new, picture=b["image_sha256"]
            )
        matching += 1
        identical_pictures += same_picture
        identical_only += not complete
        old += 4
        new += 4
        if (
            old in left
            and new in right
            and not (accepted(left[old], a) and accepted(right[new], b))
        ):
            reason = "unconfirmed receipt"
            break
    else:
        reason = "missing decision or end of run"
    return dict(
        matching_decisions=matching,
        identical_jpegs=identical_pictures,
        decisions_matched_by_identical_jpeg_only=identical_only,
        first_retained_identical_jpeg=first_common,
        next_selected_frame=old,
        next_trial_frame=new,
        end=reason,
    )


def paired_routes(parent, candidate, events, pictures):
    left = {r["frame"]: r for r in parent}
    right = {r["frame"]: r for r in candidate}
    proposals = {r["frame"]: r for r in events}
    starts = (parent[0]["frame"], candidate[0]["frame"])
    for index, (a, b) in enumerate(zip(parent, candidate)):
        elapsed = index * 4
        if (
            a["frame"] - starts[0] != elapsed
            or b["frame"] - starts[1] != elapsed
            or a["image_sha256"] != b["image_sha256"]
        ):
            return dict(
                matching_prefix=index,
                first_unmatched_pictures_or_frames=[a["frame"], b["frame"]],
            )
        if index and not (
            accepted(a, parent[index - 1]) and accepted(b, candidate[index - 1])
        ):
            return dict(
                matching_prefix=index, unconfirmed_input=[a["frame"], b["frame"]]
            )
        if action(a) != action(b):
            break
    else:
        return dict(
            matching_prefix=min(len(parent), len(candidate)), no_observed_fork=True
        )
    result = dict(matching_prefix=index, crossings=[])
    old, new = a["frame"], b["frame"]
    while new in proposals:
        proposal = proposals[new]
        a, b = left[old], right[new]
        if (action(a), action(b)) != (
            ["press_key", {"key": proposal["ordinary"]}],
            ["press_key", {"key": proposal["proposed"]}],
        ):
            break
        assert (a["maze_tiles"], a["hud"]) == (b["maze_tiles"], b["hud"])
        same_start = a["image_sha256"] == b["image_sha256"]
        check_photo(b, pictures)
        control, trial = crossing(left, old), crossing(right, new)
        if control is None or trial is None:
            result["unverified_crossing"] = [old, new]
            break
        old, new = control["arrival"]["frame"], trial["arrival"]["frame"]
        a, b = left[old], right[new]
        check_photo(b, pictures)
        alignment = until_next_fork(left, right, old, new, pictures)
        result["crossings"].append(
            dict(
                selected=control,
                trial=trial,
                same_start_jpeg=same_start,
                same_arrival_board=a["maze_tiles"] == b["maze_tiles"],
                same_arrival_hud=a["hud"] == b["hud"],
                alignment=alignment,
            )
        )
        if alignment["end"] != "different control on the same visible state":
            break
        old, new = alignment["next_selected_frame"], alignment["next_trial_frame"]
    return result


def compare_game(name):
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert sha256((HERE / "battery.patch").read_bytes()).hexdigest() == ids["patch"]
    selected = (
        HERE.parent / "maze-flower-response/july-control"
        if name == "july"
        else HERE.parent / "maze-next-floor" / (name + "-control-repeat")
    )
    trial = HERE / name
    control, before = read_game(
        selected, DATES[name], ids["selected"], ids["selected_agent"]
    )
    tested, after = read_game(
        trial, DATES[name], ids["candidate"], ids["candidate_agent"]
    )
    assert all(control[k] == tested[k] for k in ("seed", "opening", "opening_layout"))
    fields = (
        "peak",
        "steps",
        "missing",
        "clean",
        "errors",
        "bad_receipts",
        "raw_score",
        "gateway_score",
        "attempts",
    )
    events = json.loads((trial / "batteries.json").read_bytes())
    route = paired_routes(
        before,
        after,
        events,
        trial / "pictures",
    )
    retries = []
    for old, new in zip(control["attempts"], tested["attempts"]):
        if old["ordinal"] == 1:
            continue
        arms = []
        for a, rows in ((old, before), (new, after)):
            last = a["depleted_frame"] or rows[-1]["frame"]
            arms.append([r for r in rows if a["start_frame"] <= r["frame"] <= last])
        comparison = paired_routes(*arms, events, trial / "pictures")
        if comparison.get("crossings"):
            retries.append(
                dict(
                    attempt=old["ordinal"],
                    selected_start=old["start_frame"],
                    trial_start=new["start_frame"],
                    comparison=comparison,
                )
            )
    arrivals = []
    for c in route.get("crossings", []):
        if c["same_arrival_hud"]:
            continue
        pair = {}
        for arm, rows, folder in (
            ("selected", before, selected),
            ("trial", after, trial),
        ):
            frame = c[arm]["arrival"]["frame"]
            index = next(i for i, r in enumerate(rows) if r["frame"] == frame)
            row = rows[index]
            check_photo(row, folder / "pictures")
            result, end = outcome(rows, index)
            pair[arm] = dict(
                **opening(row),
                **first_reward(row["maze_tiles"]),
                next_event=result,
                next_event_frame=end,
            )
        arrivals.append(pair)
    return dict(
        date=DATES[name],
        seed=control["seed"],
        selected={k: control[k] for k in fields},
        trial={k: tested[k] for k in fields},
        route=route,
        matched_retries=retries,
        changed_entry_balances=arrivals,
    )


if __name__ == "__main__":
    print(json.dumps(compare_game(sys.argv[1]), indent=2))
