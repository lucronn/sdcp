"""Reconstruct the timing comparison from original organizer, camera and callback records."""

import argparse
import itertools
import json
import sys
from hashlib import sha256
from pathlib import Path
from statistics import median

import polars as pl

HERE = Path(__file__).resolve().parent
CASES = ("A-live", "A-playback", "B-record", "B-playback", "B-live")
ARCHES = ("x86_64", "aarch64")


def read(path):
    return json.loads(path.read_bytes())


def pictured_scores(rows, pictures):
    from dungeon_movement import pictured_hud

    confirmed = []
    previous = None
    for row in rows:
        hud = pictured_hud((pictures / (row["image"] + ".jpg")).read_bytes())
        if hud and hud["floor"] * hud["nutrients"] == hud["score"]:
            value = (hud["floor"], hud["nutrients"], hud["score"])
            if previous == value:
                confirmed.append(value)
            previous = value
        else:
            previous = None
    if not confirmed:
        return {}
    best = max(confirmed, key=lambda fields: fields[2])
    return {"floor": best[0], "nutrients": best[1], "score": best[2]}


def arm(folder, pictures, seen, duration, identity, *, game_id="blarglike", score_reader=pictured_scores):
    (game,) = read(folder / "gga_run_details.json")["per_game_results"]
    (saved,) = pl.read_parquet(folder / "submission.parquet").to_dicts()
    info = read(folder / "run.json")
    rows = read(folder / "turns.json")
    calls = list(map(json.loads, (folder / "callback.jsonl").read_bytes().splitlines()))
    expected = list(range(4, round(duration * 20), 4))
    assert (
        saved["game_id"] == game["game_id"] == game_id
        and saved["score"] == game["normalized_score"]
    )
    assert (
        info["release"] == identity["notebook"]
        and info["notebook"]
        == identity["diagnostic" if info["role"] == "playback" else "notebook"]
    )
    assert info["minutes"] * 60 == duration
    matched = True
    for i, r in enumerate(rows):
        f = r["frame"]
        assert (
            r["seconds"] == f / 20
            and r["recent"][-1] == [f / 20, r["image"]]
            and len(r["recent"]) == 4
        )
        for j, (t, key) in enumerate(r["recent"]):
            assert t == (f - 3 + j) / 20
            if key not in seen:
                assert (
                    sha256((pictures / (key + ".jpg")).read_bytes()).hexdigest() == key
                )
                seen.add(key)
        if i:
            old = rows[i - 1]
            ack = r["previous"] or {}
            matched = matched and (
                ack.get("ok") is True
                and ack.get("tool") == old["tool"]
                and old["frame"] < ack["run_frame"] <= ack["received_frame"] <= f
                and not any(
                    ack.get(k)
                    for k in ("refused", "error", "notice", "replaced", "dropped")
                )
            )
    assert len({r["frame"] for r in rows}) == len(rows)
    lookup = {r["frame"]: r for r in rows}
    for call in calls:
        r = lookup[call["frame"]]
        c = call["agent_clock"]
        assert c["session"] == info["clock_session"] and r["seconds"] == call["seconds"]
        assert r["request_ns"] <= c["start_ns"] <= c["end_ns"] <= r["reply_ns"]
        assert (
            c["end_ns"] - c["start_ns"] == call["agent_wall_ns"]
            and call["agent_thread_cpu_ns"] >= 0
        )
    render = game["render_stats"]
    cadence = game["cadence_stats"]
    clean = (
        game["status"] == "ok"
        and [r["frame"] for r in rows] == [c["frame"] for c in calls] == expected
        and len(rows) == game["steps"] == cadence["replies"]
        and matched
        and render["game_s"] == duration
        and not any(game[k] for k in ("action_errors", "dropped"))
        and not any(
            cadence[k]
            for k in ("refused", "dropped", "replaced", "reloads", "relaunches")
        )
        and not any(render.get(k) for k in ("wall_capped_s", "input_timeouts", "hangs"))
        and all(c["ok"] for c in calls)
        and not any((r.get("meta") or {}).get("error") for r in rows)
    )
    cpu = [c["agent_thread_cpu_ns"] / 1e6 for c in calls]
    scores = score_reader(rows, pictures)
    replies_ns = sum(r["reply_ns"] - r["request_ns"] for r in rows)
    gaps = [b["request_ns"] - a["reply_ns"] for a, b in itertools.pairwise(rows)]
    assert all(g >= 0 for g in gaps)
    window_ns = rows[-1]["reply_ns"] - rows[0]["request_ns"] if rows else 0
    assert replies_ns + sum(gaps) == window_ns
    out = {
        "clean": bool(clean),
        "seed": game["seed"],
        "role": info["role"],
        "salt": info["salt"],
        "decisions": len(rows),
        "frames_seen": sum(len(r["recent"]) for r in rows),
        "frames_drawn": game["picture_stats"]["drawn"],
        "elapsed_game_s": render["game_s"],
        "episode_wall_s": render["episode_wall_s"],
        "load_s": render["load_s"],
        "callback_cpu_ms": round(sum(cpu), 3),
        "median_callback_cpu_ms": round(median(cpu), 3) if cpu else None,
        "callback_wall_ms": round(sum(c["agent_wall_ns"] for c in calls) / 1e6, 3),
        "request_to_reply_ms": round(replies_ns / 1e6, 3),
        "between_requests_ms": round(sum(gaps) / 1e6, 3),
        "measured_interval_ms": round(window_ns / 1e6, 3),
        "pictured_peak": scores,
        "raw_score": game["score"],
        "saved_score": saved["score"],
        "browser": render["browser"],
        "renderer": render["gl_renderer"],
        "skips": cadence["skipped"],
        "observer_failures": render.get("observer_failures"),
        "reader_lost": render.get("reader_lost"),
    }
    return out, rows, info


def count_route_matches(first, second):
    lookup = {r["frame"]: r for r in second}
    pictures = controls = held = 0
    for r in first:
        other = lookup.get(r["frame"])
        if other is not None:
            pictures += sum(
                i == j for i, j in zip(r["recent"], other["recent"], strict=True)
            )
            controls += (r["tool"], r["params"]) == (other["tool"], other["params"])
            held += r["held"] == other["held"]
    return {
        "controls": controls,
        "held_states": held,
        "camera_frames": pictures,
    }


def matched_route(live, replay, duration):
    a, first, _ = live
    b, second, _ = replay
    counts = count_route_matches(first, second)
    expected = round(duration * 5) - 1
    valid = (
        a["clean"]
        and b["clean"]
        and a["seed"] == b["seed"]
        and a["salt"] == b["salt"]
        and counts["controls"] == counts["held_states"] == expected
        and counts["camera_frames"] == 4 * expected
    )
    return {"valid": valid, **counts}


def check_worker(root, identity):
    machine = read(root / "machine.json")
    assert (
        machine["notebook"] == identity["notebook"]
        and machine["practice_source"] == identity["practice_source"]
    )
    assert (
        machine["kit_commit"] == identity["sdk_commit"]
        and machine["architecture"] == root.name
    )
    pictures = root / "pictures"
    seen = set()
    games = {key: arm(root / key, pictures, seen, 30, identity) for key in CASES}
    assert {p.stem for p in pictures.glob("*.jpg")} == seen
    assert games["A-live"][0]["seed"] != games["B-live"][0]["seed"]
    for name, (record, rows, info) in games.items():
        assert (
            info["salt"] == "maze-clock-" + name[0].lower()
            and info["date"] == "2026-07-23"
        )
        assert info["role"] == ("playback" if name.endswith("playback") else "live")
        if info["role"] == "playback":
            original = games["A-live" if name == "A-playback" else "B-record"][1]
            tape = [
                {k: r[k] for k in ("frame", "image", "tool", "params")}
                for r in original
            ]
            assert (
                sha256(json.dumps(tape, separators=(",", ":")).encode()).hexdigest()
                == info["tape_sha256"]
            )
    capture = matched_route(games["B-record"], games["B-playback"], 30)
    pairs = {}
    for case in "AB":
        a, b = games[case + "-live"], games[case + "-playback"]
        route = matched_route(a, b, 30)
        if case == "B":
            route["valid"] = route["valid"] and capture["valid"]
        if route["valid"]:
            cpu = 100 * (1 - b[0]["callback_cpu_ms"] / a[0]["callback_cpu_ms"])
            speed = 100 * (1 - b[0]["episode_wall_s"] / a[0]["episode_wall_s"])
            route.update(
                cpu_reduction_pct=round(cpu, 3),
                episode_reduction_pct=round(speed, 3),
                met_cpu_threshold=cpu >= 80,
                met_episode_threshold=speed >= 10,
            )
        pairs[case] = route
    if not all(p["valid"] for p in pairs.values()):
        result = "unmatched"
    elif not all(p["met_cpu_threshold"] for p in pairs.values()):
        result = "callback threshold missed"
    elif all(p["met_episode_threshold"] for p in pairs.values()):
        result = "episode threshold met on both courses"
    elif not any(p["met_episode_threshold"] for p in pairs.values()):
        result = "episode threshold missed on both courses"
    else:
        result = "mixed episode times"
    return {
        "machine": machine,
        "arms": {k: v[0] for k, v in games.items()},
        "distinct_jpegs": len(seen),
        "between_seeds": count_route_matches(games["A-live"][1], games["B-live"][1]),
        "b_tape_check": capture,
        "pairs": pairs,
        "result": result,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("originals", type=Path)
    cli.add_argument("practice_source", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    sys.path.insert(0, str(args.practice_source.resolve()))
    identity = read(HERE / "identity.json")
    results = {arch: check_worker(args.originals / arch, identity) for arch in ARCHES}
    receipt = HERE / "results.json"
    if args.write:
        receipt.write_text(json.dumps(results, indent=2) + "\n")
    else:
        assert read(receipt) == results
    for arch, data in results.items():
        print(arch, data["result"], data["pairs"], flush=True)
