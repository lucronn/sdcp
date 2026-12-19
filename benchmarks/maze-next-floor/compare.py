"""Verify the two dated games from both notebooks using original pictures and action ledgers."""

import gzip
import json
import sys
from hashlib import sha256
from pathlib import Path

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
APRIL = HERE.parent / "maze-reserves/current-april"
sys.path.insert(0, str(APRIL))
from verify import accepted, counters, first_moves, minimum, read_picture

FIELDS = ("battery", "nutrients", "floor", "score")


def digest(data):
    return sha256(data).hexdigest()


def read_game(folder, day, notebook, agent, *, wall_capped=False):
    g = json.loads(gzip.decompress((folder / "run.json.gz").read_bytes()))
    facts, turns = g["practice"], g["turns"]
    [official] = g["official"]
    assert (g["served"], facts["notebook_sha256"], facts["source_sha256"]) == (
        notebook,
        notebook,
        agent,
    )
    duration = official["elapsed_s"] if wall_capped else 600
    if wall_capped:
        assert 0 < duration < 600 and facts["wall_capped_s"] == official["wall_capped_s"] == duration
    assert (facts["game"], facts["practice_date"], facts["game_s"]) == (
        "blarglike",
        day,
        duration,
    )
    assert (
        official["game_id"],
        official["status"],
        official["elapsed_s"],
        official["seed"],
    ) == ("blarglike", "ok", duration, facts["seed"])
    assert official["score"] == facts["raw_score"]
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [
        facts["gateway_row"]
    ]
    assert facts["gateway_row"]["game_id"] == facts["game"]
    assert len(turns) == facts["steps"] == official["steps"]
    replies = official["cadence_stats"]["replies"]
    if wall_capped:
        # The organizer can stop with the last issued move still awaiting an acknowledgement.
        assert len(turns) - replies in (0, 1)
    else:
        assert replies == len(turns)
    frames = [r["frame"] for r in turns]
    assert frames == sorted(set(frames))
    if wall_capped:
        assert 4 <= frames[0] <= frames[-1] <= round(duration * 20) + 1
        grid = set(range(frames[0], frames[-1] + 1, 4))
    else:
        grid = set(range(4, 12000, 4))
    missing = grid.difference(frames)
    assert not set(frames).difference(grid)
    assert facts["decision_grid"]["unobserved_points"] == len(missing)
    assert all(
        r["grid_frames"] == 4
        and r["fps"] == 20
        and r["seconds"] == r["frame"] / 20
        and len(bytes.fromhex(r["image_sha256"])) == 32
        for r in turns
    )
    bad_receipts = [
        r["frame"] for prev, r in zip(turns, turns[1:]) if not accepted(r, prev)
    ]
    assert sum(bool(r.get("agent_error")) for r in turns) == facts["agent_errors"]
    rows = {r["frame"]: r for r in turns}
    attempts = []
    for i, attempt in enumerate(g["attempts"]):
        assert attempt["ordinal"] == i + 1
        for role in ("opening", "peak", "depletion"):
            event = attempt[role]
            if event is None:
                continue
            path = folder / "pictures" / (event["sha256"] + ".jpg")
            assert (
                digest(path.read_bytes())
                == rows[event["frame"]]["image_sha256"]
                == event["sha256"]
            )
            with Image.open(path) as im:
                assert counters(im.convert("RGB")) == {k: event[k] for k in FIELDS}
        start = attempt["opening"]["frame"]
        assert start == attempt["first_observed_frame"]
        end = (
            g["attempts"][i + 1]["first_observed_frame"]
            if i + 1 < len(g["attempts"])
            else frames[-1] + 1
        )
        hud = [r["hud"] for r in turns if start <= r["frame"] < end and r.get("hud")]
        assert all(h["score"] == h["floor"] * h["nutrients"] for h in hud)
        peak = attempt["peak"]
        assert max(h["score"] for h in hud) == peak["score"]
        if i:
            receipt = attempt["restart"]
            assert attempt["origin"] == "verified_restart" and receipt is not None
            cmd = rows[receipt["issued_frame"]]
            ack = rows[receipt["acknowledged_frame"]]
            assert cmd["tool"] == "press_key" and cmd["params"]["key"].lower() == "r"
            assert (
                g["attempts"][i - 1]["depletion"]["frame"]
                <= cmd["frame"]
                < ack["frame"]
                <= start
            )
            assert accepted(ack, cmd)
        else:
            assert attempt["origin"] == "first_opening"
        depleted = attempt["depletion"]
        if depleted:
            assert (
                depleted["battery"] == 0
                and depleted["floor"] * depleted["nutrients"] == depleted["score"]
            )
        attempts.append(
            dict(
                ordinal=i + 1,
                start_frame=start,
                peak=peak["score"],
                peak_frame=peak["frame"],
                peak_floor=peak["floor"],
                peak_nutrients=peak["nutrients"],
                peak_picture=peak["sha256"],
                deepest=max(h["floor"] for h in hud),
                depleted_frame=depleted["frame"] if depleted else None,
            )
        )
    peak = max(a["peak"] for a in attempts)
    assert peak == facts["practice_score"]["value"]
    losses = {k: facts[k] for k in ("agent_errors", "refused", "dropped")}
    losses.update(
        official_errors=official["action_errors"],
        official_drops=official["dropped"],
        replaced=official["cadence_stats"]["replaced"],
    )
    opening = g["attempts"][0]["opening"]["sha256"]
    layout, _ = read_picture(folder / "pictures" / (opening + ".jpg"))
    summary = dict(
        notebook=notebook,
        steps=len(turns),
        missing=len(missing),
        bad_receipts=bad_receipts,
        errors=losses,
        clean=not (missing or bad_receipts or any(losses.values())),
        raw_score=official["score"],
        gateway_score=facts["gateway_row"]["score"],
        peak=peak,
        seed=official["seed"],
        opening=opening,
        opening_layout=digest(layout.encode()),
        attempts=attempts,
    )
    return summary, turns


def action(row):
    return [row["tool"], row["params"]]


def witnessed_successor(turns):
    """Recover consecutive floor openings seen before a decision, in temporal order."""
    openings = []
    floor = current = prior = None
    for row in turns:
        if prior is not None and (
            row["frame"] != prior["frame"] + 4 or not accepted(row, prior)
        ):
            floor = current = None
        prior = row
        hud = row.get("hud") or {}
        if hud.get("battery") == 0:
            floor = current = None
            continue
        board = row.get("maze_tiles")
        if not board or not hud or floor == hud["floor"]:
            continue
        stepped = floor is not None and hud["floor"] == floor + 1
        new = (hud["floor"], board.replace("f", "."), row["frame"]) if stepped else None
        if current is not None and new is not None:
            openings.append((current, new))
        current = new
        floor = hud["floor"]
    if current is None:
        return None
    matches = [pair for pair in openings if pair[0][:2] == current[:2]]
    if not matches or len({following[:2] for _, following in matches}) != 1:
        return None
    previous, successor = matches[-1]
    return dict(
        current_opening_frame=current[2],
        earlier_opening_frame=previous[2],
        earlier_successor_frame=successor[2],
        next_floor=successor[0],
        observations=len(matches),
        minimum_charge=minimum(successor[1]),
    )


def divergence(parent, trial, folder):
    count = 0
    for i, (a, b) in enumerate(zip(parent, trial)):
        if a["frame"] != b["frame"] or a["image_sha256"] != b["image_sha256"]:
            return dict(matched=count, first_unmatched_picture=[a["frame"], b["frame"]])
        if action(a) == action(b):
            count += 1
            continue
        path = folder / "pictures" / (b["image_sha256"] + ".jpg")
        assert digest(path.read_bytes()) == b["image_sha256"]
        board, hud = read_picture(path)
        assert hud == b["hud"] == a["hud"]
        assert board.replace("f", ".") == b["maze_tiles"].replace("f", ".")
        moves = first_moves(board, hud["battery"])
        assert accepted(parent[i + 1], a) and accepted(trial[i + 1], b)
        return dict(
            matched=count,
            frame=b["frame"],
            seconds=b["seconds"],
            picture=b["image_sha256"],
            hud=hud,
            parent=action(a),
            trial=action(b),
            stationary_exit_charge=moves,
            previously_seen_next_floor=witnessed_successor(parent[: i + 1]),
            parent_ack=parent[i + 1]["frame"],
            trial_ack=trial[i + 1]["frame"],
        )
    return dict(matched=count, same=len(parent) == len(trial))


def following_floors(turns, summary, first, folder):
    attempt = next(
        a for a in reversed(summary["attempts"]) if a["start_frame"] <= first["frame"]
    )
    limit = attempt["depleted_frame"] or turns[-1]["frame"]
    entered = {}
    for row in turns:
        if not first["frame"] < row["frame"] <= limit or not row.get("maze_tiles"):
            continue
        hud = row.get("hud") or {}
        floor = hud.get("floor")
        if floor is None or floor <= first["hud"]["floor"] or floor in entered:
            continue
        event = dict(frame=row["frame"], **hud)
        path = folder / "pictures" / (row["image_sha256"] + ".jpg")
        if path.exists():
            assert digest(path.read_bytes()) == row["image_sha256"]
            with Image.open(path) as image:
                assert counters(image.convert("RGB")) == hud
            event["picture"] = row["image_sha256"]
        entered[floor] = event
        if len(entered) == 2:
            break
    return dict(
        attempt=attempt["ordinal"],
        peak=attempt["peak"],
        deepest=attempt["deepest"],
        depleted_frame=attempt["depleted_frame"],
        next_floors=list(entered.values()),
    )


def pair(day, control, candidate, ids):
    a, before = read_game(control, day, ids["parent"], ids["parent_agent"])
    b, after = read_game(candidate, day, ids["candidate"], ids["candidate_agent"])
    assert all(a[k] == b[k] for k in ("seed", "opening", "opening_layout"))
    first = divergence(before, after, candidate)
    if "frame" in first:
        first["selected_outcome"] = following_floors(before, a, first, control)
        first["trial_outcome"] = following_floors(after, b, first, candidate)
    return dict(
        date=day,
        selected=a,
        trial=b,
        difference=b["peak"] - a["peak"],
        first_change=first,
    )


def compare():
    ids = json.loads((HERE / "identity.json").read_bytes())
    assert digest((HERE / "reserve.patch").read_bytes()) == ids["patch"]
    result = {}
    for name, day, control in (
        ("april", "2026-04-17", APRIL),
        ("september", "2026-09-16", HERE / "september-control"),
    ):
        original = pair(day, control, HERE / (name + "-trial"), ids)
        if name == "april":
            assert original["selected"]["peak"] == 352
        if original["selected"]["missing"] or original["trial"]["missing"]:
            repeated = pair(
                day,
                HERE / (name + "-control-repeat"),
                HERE / (name + "-trial-repeat"),
                ids,
            )
            assert original["selected"]["opening"] == repeated["selected"]["opening"]
            repeated["first_pair"] = original
            result[name] = repeated
        else:
            result[name] = original
    assert (
        result["april"]["selected"]["opening_layout"]
        != result["september"]["selected"]["opening_layout"]
    )
    result["score_criteria_met"] = (
        result["april"]["trial"]["peak"] > 352
        and result["april"]["difference"] > 0
        and result["september"]["difference"] >= 0
    )
    result["selection_pairs_clean"] = all(
        d[k]["clean"]
        for d in (result["april"], result["september"])
        for k in ("selected", "trial")
    )
    result["eligible_for_promotion_checks"] = (
        result["score_criteria_met"] and result["selection_pairs_clean"]
    )
    return result


if __name__ == "__main__":
    if sys.argv[1:] == ["--initial-april"]:
        ids = json.loads((HERE / "identity.json").read_bytes())
        result = pair("2026-04-17", APRIL, HERE / "april-trial", ids)
    else:
        result = compare()
    print(json.dumps(result, indent=2))
