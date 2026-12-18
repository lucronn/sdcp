"""Recalculate the first-turn, through-board and score comparisons from the recorded receipts."""

import gzip
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent


def load(p):
    return json.loads(
        gzip.decompress(p.read_bytes()) if p.suffix == ".gz" else p.read_bytes()
    )


def compare_game(base, trial, ids, day):
    summaries = {}
    for name, bundle in [("selected", base), ("candidate", trial)]:
        p = bundle["practice"]
        rows = bundle["turns"]
        frames = [r["frame"] for r in rows]
        assert (
            p["notebook_sha256"] == ids[name]
            and p["source_sha256"] == ids[name + "_agent"]
        )
        assert (
            p["practice_date"] == day
            and p["game"] == "blarglike"
            and p["game_s"] == 30.0
            and p["wall_capped_s"] is None
        )
        assert p["agent_errors"] == p["refused"] == p["dropped"] == 0
        assert (
            len(rows) == len(set(frames)) == p["steps"]
            and frames == sorted(frames)
            and frames[0] == 4
        )
        assert all(
            r["grid_frames"] == 4
            and r["frame"] % 4 == 0
            and abs(r["seconds"] * 20 - r["frame"]) < 0.001
            and r["agent_cpu_ns"] > 0
            and r["relay_ms"] > 0
            for r in rows
        )
        floor = next(
            r
            for r in rows
            if r["hud"]
            and r["hud"]["floor"] is not None
            and r["hud"].get("score", 0) > 0
        )
        valid = [
            r["hud"]["score"]
            for r in rows
            if r["hud"]
            and isinstance(r["hud"].get("floor"), int)
            and isinstance(r["hud"].get("nutrients"), int)
            and r["hud"]["score"] == r["hud"]["floor"] * r["hud"]["nutrients"]
        ]
        score = max(valid)
        assert score == p["displayed_peak"]["score"]
        missing = sorted(set(range(4, 600, 4)) - set(frames))
        first = rows[0]
        assert (first["tool"], first["params"]) == ("press_key", {"key": "Space"})
        receipt = rows[1]["previous"]
        assert receipt["tool"] == "press_key" and receipt["ok"] and not receipt["error"]
        assert receipt["frame"] == rows[1]["frame"]
        assert 4 <= receipt["run_frame"] <= receipt["received_frame"] <= receipt["frame"]
        summaries[name] = {
            "start_key_run_frame": receipt["run_frame"],
            "start_key_received_frame": receipt["received_frame"],
            "first_cpu_ms": round(first["agent_cpu_ns"] / 1e6, 3),
            "first_relay_ms": first["relay_ms"],
            "first_scored_hud": floor["frame"],
            "score": score,
            "turns": len(rows),
            "missing": missing,
        }
    assert base["practice"]["seed"] == trial["practice"]["seed"]
    by_frame = lambda b: {x["frame"]: x for x in b["turns"]}
    old, new = by_frame(base), by_frame(trial)
    photos = [
        i
        for i in sorted(old.keys() & new.keys())
        if old[i]["image_sha256"] == new[i]["image_sha256"]
    ]
    actions = [
        i
        for i in photos
        if (old[i]["tool"], old[i]["params"]) == (new[i]["tool"], new[i]["params"])
    ]
    prefix = []
    for i in range(4, 600, 4):
        if i not in actions:
            break
        prefix.append(i)
    assert 4 in photos and 4 in actions
    return dict(
        **summaries,
        same_pictures=len(photos),
        same_moves_on_same_pictures=len(actions),
        exact_opening_turns=len(prefix),
        same_first_picture=old[4]["image_sha256"],
        same_pictures_with_different_actions=sorted(set(photos) - set(actions)),
    )


def bench(records, ids):
    assert records["source"] == {
        "selected": ids["selected_agent"],
        "trial": ids["candidate_agent"],
    }
    pairs = records["pairs"]
    assert len(pairs) >= 7
    out = {}
    reference = None
    for side in ("selected", "trial"):
        first = []
        second = []
        full = []
        for p in pairs:
            rows = p[side]
            assert len(rows) > 1 and all(r["cpu_ns"] > 0 for r in rows)
            assert [r["frame"] for r in rows] == list(range(4, 4 * len(rows) + 1, 4))
            assert [r["playable"] for r in rows] == [False] * (len(rows) - 1) + [True]
            actual = [(r["frame"], r["picture"], r["action"]) for r in rows]
            if reference is None:
                reference = actual
            assert actual == reference
            first.append(rows[0]["cpu_ns"])
            second.append(rows[1]["cpu_ns"])
            full.append(sum(r["cpu_ns"] for r in rows))
        out[side] = {
            "first_cpu_ms": round(median(first) / 1e6, 3),
            "second_cpu_ms": round(median(second) / 1e6, 3),
            "through_first_board_cpu_ms": round(median(full) / 1e6, 3),
        }
    out["frame"] = reference[-1][0]
    out["pairs"] = len(pairs)
    out["first_cpu_reduction_pct"] = round(
        100 * (1 - out["trial"]["first_cpu_ms"] / out["selected"]["first_cpu_ms"]), 1
    )
    out["through_board_reduction_pct"] = round(
        100
        * (
            1
            - out["trial"]["through_first_board_cpu_ms"]
            / out["selected"]["through_first_board_cpu_ms"]
        ),
        1,
    )
    paired = [
        sum(r["cpu_ns"] for r in p["selected"]) - sum(r["cpu_ns"] for r in p["trial"])
        for p in pairs
    ]
    out["faster_pairs_through_board"] = sum(delta > 0 for delta in paired)
    out["median_paired_saving_ms"] = round(median(paired) / 1e6, 3)
    return out


def report(root=HERE):
    ids = load(root / "identity.json")
    result = {}
    for host in ("mac", "linux"):
        practice = {}
        for key, day in [("march", "2026-03-11"), ("feb", "2026-02-14")]:
            path = root / "games"
            practice[key] = compare_game(
                load(path / f"{host}-{key}-base.json.gz"),
                load(path / f"{host}-{key}-trial.json.gz"),
                ids,
                day,
            )
        result[host] = {
            "games": practice,
            "timing": bench(load(root / f"{host}-replay.json.gz"), ids),
        }
    return result


if __name__ == "__main__":
    print(json.dumps(report(), indent=2))
