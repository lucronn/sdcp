"""Recompute recorder costs and the results of both real organizer timing modes."""

import gzip
import io
import json
import re
import sys
from hashlib import sha256
from pathlib import Path
from runpy import run_path
from statistics import median

import polars as pl
from PIL import Image

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
spec = json.loads((HERE / "protocol.json").read_bytes())
q = run_path(str(BENCH / "maze-flower-on-battery-route/qualification/check.py"))
times = q["times"]
timings = q["timings"]
read = q["read"]
counters = run_path(str(BENCH / "maze-next-floor/compare.py"))["counters"]
clock_file = run_path(str(HERE / "practice_clock_file.py"))
study = run_path(str(HERE / "measure_writes.py"))


def digest(data):
    return sha256(data).hexdigest()


def corpus():
    path = BENCH / spec["corpus"] / "clocks.json.gz"
    records = read(path)
    expected = []
    for game in study["GAMES"]:
        expected.extend({k: r[k] for k in study["FIELDS"]} for r in records[game])
    raw = "".join(json.dumps(e) + "\n" for e in expected).encode()
    return len(expected), digest(path.read_bytes()), digest(raw)


def writes(host):
    report = read(HERE / host / "writes.json")
    count, original, expected = corpus()
    assert count == report["events"] == 596 and report["corpus_sha256"] == original
    assert (
        expected == report["jsonl_sha256"]
        and len(report["pairs"]) == spec["pairs"] == 12
    )
    costs = {"text": [], "mapped": []}
    for i, pair in enumerate(report["pairs"]):
        order = spec["first_pair"]
        assert [p["mode"] for p in pair] == (order if i % 2 == 0 else order[::-1])
        for p in pair:
            costs[p["mode"]].append(p)
            assert p["jsonl_sha256"] == expected
            for clock in ("cpu", "wall"):
                record, export, total = (
                    p[name + "_" + clock + "_ns"]
                    for name in ("record", "export", "total")
                )
                assert 0 < record <= total and record + export <= total
                assert (export == 0) == (p["mode"] == "text")
    columns = (
        "record_cpu_ns",
        "record_wall_ns",
        "export_cpu_ns",
        "total_cpu_ns",
        "total_wall_ns",
    )
    us = {
        mode: {
            name.removesuffix("_ns") + "_us": round(
                median(p[name] for p in pairs) / count / 1000, 3
            )
            for name in columns
        }
        for mode, pairs in costs.items()
    }
    reduction = 1 - median(p["record_cpu_ns"] for p in costs["mapped"]) / median(
        p["record_cpu_ns"] for p in costs["text"]
    )
    wins = sum(
        m["record_cpu_ns"] < t["record_cpu_ns"]
        for t, m in zip(costs["text"], costs["mapped"], strict=True)
    )
    return {
        "paired_files": 12,
        "events_per_file": count,
        "canonical_jsonl_sha256": expected,
        "median_per_event": us,
        "lower_recording_cpu_pairs": wins,
        "recording_cpu_reduction_pct": round(reduction * 100, 2),
        "met_recording_target": wins >= 9 and reduction >= 0.30,
    }


def lines(path):
    return list(map(json.loads, gzip.decompress(path.read_bytes()).splitlines()))


def episode(host, mode):
    path = HERE / host / "episodes" / mode
    job = read(path / "job.json")
    flag = "--profile-decisions-mapped" if mode == "mapped" else "--profile-decisions"
    assert job["options"] == [
        "--game",
        spec["game"],
        "--minutes",
        str(spec["minutes"]),
        "--practice-date",
        spec["date"],
        *spec["options"],
        flag,
    ]
    assert (job["host"], job["mode"], job["exit"]) == (host, mode, 0)
    assert 0 < job["start_ns"] < job["end_ns"]
    practice = read(path / "practice.json.gz")
    ready = read(path / "listening.json")
    (official,) = read(path / "gga_run_details.json.gz")["per_game_results"]
    assert (
        ready["notebook_sha256"]
        == job["notebook"]
        == practice["notebook_sha256"]
        == spec["candidate"]
    )
    assert (
        practice["source_sha256"] == spec["candidate_agent"]
        and practice["practice_date"] == spec["date"]
    )
    assert (
        practice["practice_request_builder"] == "reuse-tool-catalog"
        and practice["minutes"] == 0.5
    )
    assert official["seed"] == practice["seed"] and official["status"] == "ok"
    assert official["game_id"] == practice["game"] == spec["game"]
    assert (
        official["render_stats"]["game_s"] == practice["game_s"] == 30
        and practice["wall_capped_s"] is None
    )
    assert official["score"] == practice["raw_score"]
    assert pl.read_parquet(path / "submission.parquet").to_dicts() == [
        practice["gateway_row"]
    ]
    turns, clocks, calls = (
        lines(path / (name + ".jsonl.gz"))
        for name in ("turns", "decision-timings", "agent-timings")
    )
    session = ready["profile_clock"]["session"]
    decision_timing = practice["decision_timing"]
    assert (
        len(turns)
        == len(clocks)
        == len(calls)
        == official["steps"]
        == practice["steps"]
        == official["cadence_stats"]["replies"]
        == decision_timing["paired_calls"]
    )
    assert session == decision_timing["clock_session"]
    binary = path / "agent-timings.bin.gz"
    assert binary.exists() == (mode == "mapped")
    raw_binary_bytes = 0
    if binary.exists():
        source = io.BytesIO(gzip.decompress(binary.read_bytes()))
        raw_binary_bytes = source.getbuffer().nbytes
        export = io.StringIO()
        original = clock_file["MappedTimingReader"](source, export, session)
        for _ in calls:
            assert original.readline()
        assert original.readline() == "" and not any(source.read())
        assert export.getvalue().encode() == gzip.decompress(
            (path / "agent-timings.jsonl.gz").read_bytes()
        )
    grid = set(range(4, 600, 4))
    frames = [r["frame"] for r in turns]
    assert frames == sorted(set(frames)) and set(frames) <= grid
    missing = sorted(grid - set(frames))
    assert len(missing) == practice["decision_grid"]["unobserved_points"]
    measured = {}
    for row, clock, call in zip(turns, clocks, calls, strict=True):
        measured[row["frame"]] = intervals = times(row, clock, call, session)
        intervals["agent_to_return_ms"] = clock["intervals"]["agent_to_return_ns"] / 1e6
        assert (
            row["seconds"] == row["frame"] / 20
            and len(bytes.fromhex(row["image_sha256"])) == 32
        )
    assert digest((path / "opening.jpg").read_bytes()) == turns[0]["image_sha256"]
    peak = read(path / "best.json")
    assert all(practice["displayed_peak"][k] == v for k, v in peak.items())
    row = next(r for r in turns if r["frame"] == peak["frame"])
    assert row["image_sha256"] == digest((path / "best.jpg").read_bytes())
    with Image.open(path / "best.jpg") as jpeg:
        hud = counters(jpeg.convert("RGB"))
    assert all(hud[k] == row["hud"][k] == peak[k] for k in hud)
    assert (
        peak["score"]
        == hud["floor"] * hud["nutrients"]
        == max(r["hud"]["score"] for r in turns if r.get("hud"))
    )
    assert practice["agent_errors"] == sum(bool(r.get("agent_error")) for r in turns)
    report = {
        "seed": practice["seed"],
        "delivered": len(turns),
        "missing": missing,
        "pictured_score": peak["score"],
        "floor": hud["floor"],
        "food": hud["nutrients"],
        "gateway_score": practice["gateway_row"]["score"],
        "callback_errors": practice["agent_errors"],
        "additional_binary_file_bytes": raw_binary_bytes,
        "bad_control_receipts": q["acknowledgements"](turns),
        "refused": practice["refused"],
        "dropped": practice["dropped"],
        "organizer_errors": official["action_errors"],
        "organizer_dropped": official["dropped"],
        "replaced": official["cadence_stats"]["replaced"],
    }
    return report, {r["frame"]: r for r in turns}, measured, job


def host_result(host):
    folder = HERE / host
    suite = (folder / "suite.log").read_text()
    assert re.search(r"(?m)^OK\s*$", suite) and "skipped=" not in suite
    tests = int(re.search(r"Ran (\d+) tests", suite).group(1))
    modes = {mode: episode(host, mode) for mode in ("text", "mapped")}
    first, second = spec["host_order"][host]
    assert modes[first][3]["end_ns"] <= modes[second][3]["start_ns"]
    assert modes["text"][0]["seed"] == modes["mapped"][0]["seed"]
    a, b = (entry[1] for entry in modes.values())
    shared = sorted(a.keys() & b.keys())
    same = [f for f in shared if a[f]["image_sha256"] == b[f]["image_sha256"]]
    match = [f for f in same if all(a[f][k] == b[f][k] for k in ("tool", "params"))]
    durations = {
        mode: {
            field: timings([entry[2][f][field] for f in match])
            for field in ("relay_ms", "agent_to_return_ms", "thread_cpu_ms")
        }
        for mode, entry in modes.items()
    }
    return {
        "tests": tests,
        "writes": writes(host),
        "games": {m: e[0] for m, e in modes.items()},
        "paired": {
            "shared_frames": len(shared),
            "same_game_picture": len(same),
            "same_picture_and_action": len(match),
            "timings": durations,
        },
    }


def check():
    for name in ("practice_clock_file.py", "tests/test_mapped_practice_clocks.py"):
        assert digest((HERE / Path(name).name).read_bytes()) == spec["revised"][name]
    assert digest((HERE / "practice.patch").read_bytes()) == spec["patch"]
    hosts = {h: host_result(h) for h in spec["host_order"]}
    return {
        "hosts": hosts,
        "both_recording_targets_met": all(
            h["writes"]["met_recording_target"] for h in hosts.values()
        ),
    }


if __name__ == "__main__":
    print(json.dumps(host_result(sys.argv[1]) if sys.argv[1:] else check(), indent=2))
