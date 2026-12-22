"""Reconcile complete four-game schedules and reconstruct both ends of each profiled reply."""

from argparse import ArgumentParser
from bisect import bisect_left
from datetime import datetime
import gzip
import json
from math import ceil, isfinite
from pathlib import Path
import sys

from run_circuits import PINS, SLOTS, HERE
from retain_circuits import GAMES
from roster import compare_circuits, read_circuit

sys.path.insert(0, str(HERE.parent))
from diagnose_clock import same
from score_tables import clock_clean, read

sys.path.insert(0, str(HERE.parents[2] / "decision-timing/decision-grid"))
from practice_grid import gap_evidence

REFERENCE = HERE.parents[1] / "gate-approach/qualification/stock"
GRID = tuple(range(4, 600, 4))
PHASES = ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")


def lines(path):
    blob = path.read_bytes()
    if path.suffix == ".gz":
        blob = gzip.decompress(blob)
    return [json.loads(line) for line in blob.splitlines()]


def clock_values(turn, event, session):
    a = turn["gateway_clock"]
    b = event["agent_clock"]
    assert session == a["session"] == b["session"]
    assert (
        turn["frame"] == event["frame"]
        and turn["seconds"] == event["seconds"]
        and event["ok"]
    )
    marks = [
        a["request_start_ns"],
        a["request_ready_ns"],
        b["start_ns"],
        b["end_ns"],
        a["reply_ns"],
    ]
    assert all(type(n) is int and n >= 0 for n in marks) and marks == sorted(marks)
    parts = {n: y - x for n, x, y in zip(PHASES, marks[:-1], marks[1:], strict=True)}
    total = marks[-1] - marks[0]
    assert (
        parts["agent_ns"] == event["agent_wall_ns"]
        and event["agent_thread_cpu_ns"] >= 0
    )
    assert (
        event["relay_ms"] == turn["relay_ms"]
        and abs(total - round(turn["relay_ms"] * 1e6)) <= 500
    )
    assert event["intervals"] == dict(
        parts, elapsed_ns=total, preparation_cpu_ns=a["preparation_cpu_ns"]
    )
    assert sum(parts.values()) == total
    return {
        **{key[:-3] + "_ms": round(v / 1e6, 3) for key, v in parts.items()},
        "agent_cpu_ms": round(event["agent_thread_cpu_ns"] / 1e6, 3),
    }


def gap_budget(before, after, event):
    """Compare recorded time with the largest deadline consistent with the receipt."""
    if before is None or after is None:
        return None
    receipt = gap_evidence(before, after, before["grid_frames"])
    result = {"accounting": receipt, "clock_comparison": None}
    if event is None:
        return result
    assert event["following_gap"]["accounting"] == receipt
    limits = receipt.get("wall_limit_ms_range")
    if limits:
        elapsed = event["intervals"]["elapsed_ns"]
        outside_cpu = elapsed - event["agent_thread_cpu_ns"]
        outside_callback = elapsed - event["agent_wall_ns"]
        largest_limit_ns = limits[1] * 1_000_000
        result["clock_comparison"] = dict(
            outside_thread_cpu_ms=round(outside_cpu / 1e6, 3),
            outside_callback_ms=round(outside_callback / 1e6, 3),
            outside_thread_cpu_over_limit=outside_cpu > largest_limit_ns,
            outside_callback_over_limit=outside_callback > largest_limit_ns,
        )
    return result


def timeline(rows, ref, folder, session):
    frames = sorted(rows)
    assert frames and all(f in GRID for f in frames)
    assert all(isfinite(r["relay_ms"]) and r["relay_ms"] >= 0 for r in rows.values())
    profile_path = folder / "decision-timings.jsonl.gz"
    assert profile_path.exists() == bool(session)
    if session:
        events = dict(zip(frames, lines(profile_path), strict=True))
        parts = {f: clock_values(rows[f], e, session) for f, e in events.items()}
        starts = [rows[f]["gateway_clock"]["request_start_ns"] for f in frames]
        ends = [rows[f]["gateway_clock"]["reply_ns"] for f in frames]
        assert all(stop <= start for stop, start in zip(ends, starts[1:]))
    else:
        events = {}
        parts = {}
        assert all("gateway_clock" not in row for row in rows.values())

    def detail(f):
        if f not in rows:
            return None
        row = rows[f]
        return dict(
            frame=f,
            game_s=row["seconds"],
            relay_ms=row["relay_ms"],
            same_picture_as_reference=f in ref
            and row["image_sha256"] == ref[f]["image_sha256"],
            same_control_as_reference=f in ref
            and (row["tool"], row["params"]) == (ref[f]["tool"], ref[f]["params"]),
            phases=parts.get(f),
        )

    missing = [f for f in GRID if f not in rows]
    groups = []
    for f in missing:
        if groups and f == groups[-1][-1] + 4:
            groups[-1].append(f)
        else:
            groups.append([f])
    gaps = []
    for group in groups:
        pos = bisect_left(frames, group[0])
        before = frames[pos - 1] if pos else None
        after = frames[pos] if pos < len(frames) else None
        ack = (
            rows[after]["previous"]
            if after is not None and before is not None
            else None
        )
        gaps.append(
            dict(
                missing=group,
                preceding=detail(before),
                next_frame=after,
                acknowledgment=ack,
                budget=gap_budget(
                    rows.get(before), rows.get(after), events.get(before)
                ),
            )
        )
    times = sorted(rows[f]["relay_ms"] for f in frames)
    return dict(
        observed=len(rows),
        missing=missing,
        gaps=gaps,
        p95_relay_ms=times[ceil(0.95 * len(times)) - 1],
        slowest=detail(max(frames, key=lambda f: rows[f]["relay_ms"])),
        frame384=detail(384),
        received388=388 in rows,
        versus_reference=same(ref, rows),
    )


def measured(root):
    schedule = lines(root / "schedule.jsonl")
    assert len(schedule) == 2 * len(SLOTS)
    assert all(
        a["monotonic_ns"] < b["monotonic_ns"]
        and datetime.fromisoformat(a["utc"]) <= datetime.fromisoformat(b["utc"])
        for a, b in zip(schedule, schedule[1:])
    )
    reference = read_circuit(REFERENCE, PINS["released"])
    runs = {}
    loaded = {}
    sessions = []
    for i, (slot, role, clocked) in enumerate(SLOTS):
        start, finish = schedule[2 * i : 2 * i + 2]
        assert (
            start["slot"] == finish["slot"] == slot
            and start["event"] == "start"
            and finish["event"] == "finish"
            and finish["status"] == 0
        )
        assert (
            start["role"] == role
            and start["clocks"] == clocked
            and start["notebook"] == PINS[role]
        )
        folder = root / slot
        listener = read(folder / "listener.json")
        assert type(listener["pid"]) is int and listener["pid"] > 0
        assert (
            listener["notebook_sha256"] == PINS[role]
            and bool(listener.get("profile_clock")) == clocked
        )
        session = listener["profile_clock"]["session"] if clocked else None
        if session:
            sessions.append(session)
        practice = read(folder / "practice.json")
        previous = REFERENCE if role == "released" else HERE.parent / "stock"
        expected_source = read(previous / "practice.json")["source_sha256"]
        assert (
            practice["practice_request_builder"] == "reuse-tool-catalog"
            and "practice_seed_salt" not in practice
            and practice["source_sha256"] == expected_source
            and all(e["source_sha256"] == expected_source for e in practice["episodes"])
        )
        raw = read(folder / "gga_run_details.json")["per_game_results"]
        games = read_circuit(folder, PINS[role])
        loaded[slot] = games
        comparison = compare_circuits(reference, games)
        by_game = {}
        for game, record, episode in zip(GAMES, raw, practice["episodes"], strict=True):
            rows, meta = games[game]
            assert meta["seed"] == reference[game][1]["seed"] == episode["seed"]
            time = timeline(rows, reference[game][0], folder / game, session)
            clean = (
                meta["clean"]
                and clock_clean(record)
                and record["elapsed_s"] == 30
                and record["picture_stats"]["drawn"] == 600
            )
            by_game[game] = dict(
                timing=time,
                complete=clean,
                same_reference=comparison[game]["qualifies"],
                pictured_value=meta["value"],
                unit=meta["unit"],
                organizer_score=meta["organizer_score"],
                saved_score=meta["normalized_score"],
                drawn=record["picture_stats"]["drawn"],
                game_s=record["elapsed_s"],
            )
        runs[slot] = dict(
            eligible=all(
                v["complete"] and v["same_reference"] for v in by_game.values()
            ),
            games=by_game,
            delivered=sum(v["timing"]["observed"] for v in by_game.values()),
            matched_controls=sum(
                v["timing"]["versus_reference"]["matching_controls"]
                for v in by_game.values()
            ),
            matched_pictures=sum(
                v["timing"]["versus_reference"]["matching_pictures"]
                for v in by_game.values()
            ),
            load_at_start=start.get("load_average"),
        )
    assert len(set(sessions)) == 2
    pairs = {}
    for mode in ("clocked", "ordinary"):
        pair = compare_circuits(loaded[mode + "-release"], loaded[mode + "-trial"])
        pairs[mode] = {
            g: {
                k: s[k] for k in ("matching_controls", "matching_pictures", "qualifies")
            }
            for g, s in pair.items()
        }
    return dict(
        runs=runs,
        pairs=pairs,
        eligible=all(s["eligible"] for s in runs.values())
        and all(m["qualifies"] for pair in pairs.values() for m in pair.values()),
    )


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--write", action="store_true")
    args = cli.parse_args()
    value = measured(args.root)
    if args.write:
        (HERE / "results.json").write_text(json.dumps(value, indent=2) + "\n")
    else:
        assert value == read(HERE / "results.json")
    for slot, r in value["runs"].items():
        print(slot, r["delivered"], r["matched_pictures"], r["eligible"])
