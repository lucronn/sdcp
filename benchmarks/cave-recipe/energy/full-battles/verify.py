"""Compare complete practice runs and check the continuous survival interval from actual turns."""

import json
from hashlib import sha256
from pathlib import Path
from runpy import run_path
import sys

HERE = Path(__file__).resolve().parent
BUILD_STUDY = HERE.parents[2] / "cave-building-spend"
sys.path.insert(0, str(BUILD_STUDY))
spending = run_path(str(BUILD_STUDY / "verify.py"))
read, summarize = spending["read"], spending["summarize"]
picture_checks = run_path(str(HERE / "pictures.py"))


def survival(record):
    turns = record["turns"]
    best = start = previous = None
    for row in turns:
        if row["cave_scene"] == "battle":
            if (
                previous is None
                or previous["cave_scene"] != "battle"
                or previous["grid_frames"] != row["grid_frames"]
                or row["frame"] - previous["frame"] != row["grid_frames"]
                or not 0 < row["seconds"] - previous["seconds"] <= 2
            ):
                start = row
            elapsed = round(row["seconds"] - start["seconds"], 2)
            if best is None or elapsed > best[0]:
                best = (elapsed, start, row)
        previous = row
    assert best is not None
    seconds, first, last = best
    interval = record["practice"]["cave_survival"]["best_battle_hud_interval"]
    assert (first["frame"], last["frame"], seconds) == (
        interval["start_frame"],
        interval["end_frame"],
        interval["duration_s"],
    )
    for which, turn in [("start", first), ("end", last)]:
        photo = interval["images"][which]
        assert photo["sha256"] == turn["image_sha256"]
        assert record["images"][photo["image"]] == photo["sha256"] + ".jpg"
    return dict(
        seconds=seconds,
        start_s=first["seconds"],
        end_s=last["seconds"],
        start_frame=first["frame"],
        end_frame=last["frame"],
    )


def counters(record, cutoff):
    digs = []
    paid = []
    for row in record["turns"]:
        if row["seconds"] > cutoff:
            break
        dig = row.get("dig_outcome", {})
        if dig.get("outcome") == "excavated":
            digs.append(dig["click_frame"])
        if "cave_build_spend" in row:
            spend = row["cave_build_spend"]
            paid.append(
                dict(
                    ordered=spend["seconds"],
                    paid=row["seconds"],
                    site=spend["point"],
                    kind=spend["recipe"],
                    stone=[spend["stone"], spend["stone_after"]],
                )
            )
    assert len(digs) == len(set(digs))
    return dict(digs=len(digs), buildings=len(paid), payments=paid)


def comparison(old, new, *, max_seconds=None):
    assert old["practice"]["seed"] == new["practice"]["seed"]
    assert old["practice"]["practice_date"] == new["practice"]["practice_date"]

    def by_frame(record):
        return {
            r["frame"]: r
            for r in record["turns"]
            if max_seconds is None or r["seconds"] <= max_seconds
        }

    left, right = by_frame(old), by_frame(new)
    overlap = sorted(left.keys() & right.keys())
    pictures = actions = 0
    first = first_action = None
    for frame in overlap:
        a, b = left[frame], right[frame]
        assert a["seconds"] == b["seconds"]
        same_picture = a["image_sha256"] == b["image_sha256"]
        same_action = (a["tool"], a["params"]) == (b["tool"], b["params"])
        pictures += same_picture
        actions += same_action
        if first is None and not (same_picture and same_action):
            first = dict(
                frame=frame,
                seconds=a["seconds"],
                same_picture=same_picture,
                before=[a["tool"], a["params"]],
                after=[b["tool"], b["params"]],
            )
        if first_action is None and not same_action:
            first_action = dict(
                frame=frame,
                seconds=a["seconds"],
                same_picture=same_picture,
                before=[a["tool"], a["params"]],
                after=[b["tool"], b["params"]],
            )
    return dict(
        shared_turns=len(overlap),
        only_control=len(left) - len(overlap),
        only_trial=len(right) - len(overlap),
        matching_pictures=pictures,
        matching_actions=actions,
        first_difference=first,
        first_changed_action=first_action,
    )


def boards(control, trial):
    left, a = picture_checks["opening_tiles"](control)
    right, b = picture_checks["opening_tiles"](trial)
    differences = [
        [x, y, a.get((x, y)), b.get((x, y))]
        for x, y in sorted(a.keys() | b.keys())
        if a.get((x, y)) != b.get((x, y))
    ]
    return dict(
        control_picture=left["image_sha256"],
        trial_picture=right["image_sha256"],
        control_tiles=len(a),
        trial_tiles=len(b),
        different_tiles=differences,
    )


def first_site(record):
    return next(
        (
            row["seconds"]
            for row in record["policy"]
            if (row["after"] or {}).get("action") == "inspect site"
        ),
        None,
    )


def early_site_returns(record):
    # The ordinary cooldown starts on the completed inspection, in game seconds.
    inspected = {}
    early = []
    for row, step in zip(record["turns"], record["policy"], strict=True):
        if row["cave_scene"] != "battle":
            inspected.clear()
            continue
        now = step["seconds"]
        before, after = step["before"] or {}, step["after"] or {}
        if before.get("action") == "inspect site" and before != after:
            point = tuple(before["point"])
            inspected.pop(point, None)
            hover = before["hover"] or point
            expected = [round(hover[0] * 1600 / 960), round(hover[1] * 900 / 540)]
            if (
                after.get("action") != "build"
                and now - before["time"] >= 0.6
                and step["held"].get("pointer") == expected
                and step["balances"]
                and step["balances"][-1]
                and None not in step["balances"][-1]
            ):
                inspected[point] = now
        if after.get("action") == "dig":
            inspected.pop(tuple(after["point"]), None)
        if after.get("action") == "inspect site" and step["action"]["tool"] == "move":
            point = tuple(after["point"])
            prior = inspected.pop(point, None)
            if prior is not None and now < prior + 6:
                early.append(dict(site=list(point), inspected=prior, revisited=now))
    return early


def run(name):
    role = "parent" if name.endswith("control") else "candidate"
    ids = HERE.parent / "identity.json"
    folder = HERE / "games"
    record = read(folder / (name + ".json.gz"))
    summary = summarize(name, games=folder, identity=ids, role=role)
    practice = record["practice"]
    actual = counters(record, float("inf"))
    assert (summary["digs"], summary["buildings"]) == (
        actual["digs"],
        actual["buildings"],
    )
    assert practice["practice_date"] == "2026-09-06" and practice["game"] == "cavebots"
    official = record["official"][0]
    assert official["render_stats"]["game_s"] == practice["game_s"]
    assert official["action_errors"] == practice["agent_errors"]
    missing = practice["decision_grid"]["unobserved_points"]
    grid = record["turns"][0]["grid_frames"]
    fps = record["turns"][0]["fps"]
    expected = round(practice["minutes"] * 60 * fps / grid) - 1
    frames = [row["frame"] for row in record["turns"]]
    assert all(a < b for a, b in zip(frames, frames[1:]))
    assert all(frame % grid == 0 and 0 < frame <= expected * grid for frame in frames)
    assert missing == (frames[-1] - frames[0]) // grid + 1 - len(frames)
    elapsed = practice["game_s"]
    score = practice["practice_score"]
    best = survival(record)
    cards = []
    by_frame = {row["frame"]: row for row in record["turns"]}
    for dialog in practice["cave_survival"]["dialogs"]:
        if not dialog.get("card"):
            continue
        row = by_frame[dialog["frame"]]
        assert row["cave_scene"] == "dialog" and row["cave_card"] == dialog["card"]
        key = row["image_sha256"]
        assert (
            sha256((HERE / "pictures" / (key + ".jpg")).read_bytes()).hexdigest() == key
        )
        cards.append(dict(frame=row["frame"], image=key, **row["cave_card"]))
    if score["evidence"] == "continuous_battle_hud":
        assert score["value"] == best["seconds"] and score["lower_bound"] is True
    elif score["evidence"] == "printed_battle_clock":
        assert (
            score["value"] == max(c["duration_s"] for c in cards)
            and score["lower_bound"] is False
        )
    minutes = round(practice["minutes"])
    checkpoints = {
        str(t): {k: v for k, v in counters(record, 60 * t).items() if k != "payments"}
        for t in range(1, minutes + 1)
        if 60 * t <= elapsed
    }
    return record, dict(
        minutes=minutes,
        observed_game_s=elapsed,
        wall_capped=practice["wall_capped_s"],
        scheduled=expected,
        delivered=summary["steps"],
        interior_missing=missing,
        before_first=frames[0] // grid - 1,
        after_last=expected - frames[-1] // grid,
        missed_before_end=sorted(set(range(grid, frames[-1], grid)) - set(frames)),
        first_site_inspection_s=first_site(record),
        speed=practice["rendering"]["speed"],
        early_site_returns=early_site_returns(record),
        errors=summary["errors"],
        official_score=official["score"],
        score_evidence=score["evidence"],
        measured_seconds=score["value"],
        lower_bound=score["lower_bound"],
        result_cards=cards,
        survival=best,
        by_minute=checkpoints,
        digs=actual["digs"],
        buildings=actual["buildings"],
        payments=actual["payments"],
    )


def main():
    runs = {}
    records = {}
    hosts = ("mac", "linux", "linux-extended")
    for host in hosts:
        for role in ("control", "trial"):
            name = host + "-" + role
            records[name], runs[name] = run(name)
    openings = {}
    for role in ("control", "trial"):
        short = read(HERE.parent / "games" / ("september-" + role + ".json.gz"))
        openings[role] = comparison(short, records["mac-" + role], max_seconds=59.8)
    pairs = {
        host: comparison(records[host + "-control"], records[host + "-trial"])
        for host in hosts
    }
    for host, cap in [("linux", 300), ("linux-extended", 480), ("mac", 840)]:
        for role in ("control", "trial"):
            assert records[host + "-" + role]["practice"]["rendering"]["wall_s"] == cap
    openings_by_host = {
        host: boards(records[host + "-control"], records[host + "-trial"])
        for host in hosts
    }
    pictures = {
        name: picture_checks["examine"](record) for name, record in records.items()
    }
    card_text = read(HERE / "card-text.json")
    [card] = runs["mac-trial"]["result_cards"]
    duration = card["duration_s"]
    clock = f"{duration // 3600:02d}:{duration // 60 % 60:02d}:{duration % 60:02d}"
    assert card["image"] == card_text["image"] and card["outcome"] == "defeat"
    assert card_text["text"].endswith(
        f"Defeat! easy {clock} {card['bots_created']} {card['tiles_excavated']} OK"
    )
    return dict(
        runs=runs,
        previous_mac_minute=openings,
        matched_pairs=pairs,
        opening_boards=openings_by_host,
        pictured=pictures,
    )


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
