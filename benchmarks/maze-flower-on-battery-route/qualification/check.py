"""Reconcile organizer delivery and pictured outcomes for both practice modes."""

import gzip
import json
import sys
from itertools import pairwise
from math import ceil
from pathlib import Path
from runpy import run_path
from statistics import median

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
PROTOCOL = HERE / "protocol.json"
SPEC = json.loads(PROTOCOL.read_bytes())
sys.path.insert(0, str(HERE.parent))
dated_reader = run_path(str(HERE.parent / "check.py"))
circuit_score = run_path(str(BENCH / "maze-next-refill/circuit.py"))["check"]
compare_circuits = run_path(str(BENCH / "pictured-toggle-puzzle/compare_practice.py"))[
    "compare"
]
times = run_path(str(BENCH / "contest-image-start/check.py"))["times"]


def read(path):
    data = path.read_bytes()
    return json.loads(gzip.decompress(data) if path.suffix == ".gz" else data)


def timings(values):
    if not values:
        return None
    ordered = sorted(values)
    return {
        "count": len(ordered),
        "median_ms": round(median(ordered), 4),
        "p95_ms": round(ordered[ceil(len(ordered) * 0.95) - 1], 4),
        "over_150_ms": sum(v > 150 for v in ordered),
    }


def check_job(host, slot):
    layout = SPEC["circuits"]
    dated = slot in SPEC["dated"]
    day = slot if dated else layout["date"]
    options = ["--practice-date", day, *layout["options"]]
    options += (
        ["--game", "blarglike", "--minutes", "10", "--maze-motion"]
        if dated
        else ["--games", "all", "--minutes", str(layout["minutes"])]
    )
    if slot == "profiled":
        options.append(layout["profile_option"])
    job = read(HERE / host / slot / "job.json")
    assert (
        job["host"],
        job["slot"],
        job["role"],
        job["notebook"],
        job["date"],
        job["options"],
    ) == (host, slot, "trial", SPEC["candidate"], day, options)
    assert 0 < job["start_ns"] < job["end_ns"]
    return job


def acknowledgements(rows):
    return sum(
        not (
            ack.get("ok")
            and not ack.get("error")
            and ack.get("tool") == older["tool"]
            and ack.get("frame") == newer["frame"]
        )
        for older, newer in pairwise(rows)
        for ack in [newer["previous"]]
    )


def audit_circuit(host, mode, control):
    path = HERE / host / mode
    assert check_job(host, mode)["exit"] == 0
    circuit, practice, official = (
        read(path / (name + ".json.gz"))
        for name in ("circuit", "practice", "gga_run_details")
    )
    layout = SPEC["circuits"]
    assert practice["game_order"] == circuit["order"] == layout["games"]
    assert practice["notebook_sha256"] == SPEC["candidate"]
    assert practice["source_sha256"] == SPEC["candidate_agent"]
    assert official["per_game_results"] == circuit["official"]
    profiled = mode == "profiled"
    clock_file, agent_file = path / "clocks.json.gz", path / "agent-timings.jsonl.gz"
    assert clock_file.exists() == agent_file.exists() == profiled
    clocks = read(clock_file) if profiled else {}
    calls = (
        iter(map(json.loads, gzip.decompress(agent_file.read_bytes()).splitlines()))
        if profiled
        else iter(())
    )
    if profiled:
        assert set(clocks) == set(circuit["order"])
    audit = circuit_score(path, PROTOCOL)
    sessions = set()
    for name, receipt in zip(circuit["order"], practice["episodes"], strict=True):
        game = circuit["games"][name]
        assert game["receipt"] == receipt
        assert (
            receipt["practice_request_builder"]
            == practice["practice_request_builder"]
            == "reuse-tool-catalog"
        )
        rows = game["turns"]
        assert ("decision_timing" in receipt) == profiled
        result = audit["games"][name]
        result["bad_control_receipts"] = acknowledgements(rows)
        result["relay"] = timings([r["relay_ms"] for r in rows])
        if profiled:
            report = receipt["decision_timing"]
            session = report["clock_session"]
            sessions.add(session)
            assert len(rows) == report["paired_calls"] == len(clocks[name])
            gaps = {g["frame"]: g for g in result["gaps"]}
            for row, clock in zip(rows, clocks[name], strict=True):
                times(row, clock, next(calls), session)
                if row["frame"] in gaps:
                    intervals = clock["intervals"]
                    gaps[row["frame"]]["interval_ms"] = {
                        k.removesuffix("_ns"): round(intervals[k] / 1e6, 4)
                        for k in (
                            "prepare_ns",
                            "ready_to_agent_ns",
                            "agent_ns",
                            "agent_to_return_ns",
                        )
                    }
                    gaps[row["frame"]]["decision_cpu_ms"] = round(
                        clock["agent_thread_cpu_ns"] / 1e6, 4
                    )
        else:
            assert all(
                "gateway_clock" not in r and "agent_clock" not in r for r in rows
            )
        result["control_value"] = control["games"][name]["value"]
    assert next(calls, None) is None and len(sessions) == int(profiled)
    audit["all_scores_met"] = all(
        g["value"] >= g["control_value"] for g in audit["games"].values()
    )
    audit["passed"] = (
        audit["clean"]
        and audit["all_scores_met"]
        and all(g["bad_control_receipts"] == 0 for g in audit["games"].values())
    )
    reference = BENCH / layout["references"][host]
    audit["against_installed"] = compare_circuits(reference, path)["games"]
    return audit


def paired_modes(host):
    folders = [HERE / host / mode for mode in ("ordinary", "profiled")]
    by_game = [read(p / "circuit.json.gz")["games"] for p in folders]
    result = compare_circuits(*folders)["games"]
    for name, counts in result.items():
        a, b = ({r["frame"]: r for r in data[name]["turns"]} for data in by_game)
        frames = sorted(
            f
            for f in a.keys() & b.keys()
            if all(a[f][k] == b[f][k] for k in ("image_sha256", "tool", "params"))
        )
        assert len(frames) == counts["same_control_on_same_picture"]
        counts["matched_relay"] = {
            mode: timings([data[f]["relay_ms"] for f in frames])
            for mode, data in (("ordinary", a), ("profiled", b))
        }
    return result


def dated(day):
    reference = SPEC["dated"][day]
    load = dated_reader["load_game"]
    trial = load(HERE / "mac" / day, day, "candidate", SPEC, True)
    control = load(BENCH / reference["reference"], day, "selected", SPEC, False)
    info = dated_reader["describe"](trial)
    assert dated_reader["describe"](control)["points"] == reference["minimum_score"]
    return {
        "trial": info,
        "minimum": reference["minimum_score"],
        "passed": info["clean"]
        and info["delivered"] == 2999
        and info["points"] >= reference["minimum_score"],
        "comparison": dated_reader["comparison"](control, trial),
    }


def host_circuits(host):
    ref = BENCH / SPEC["circuits"]["references"][host]
    control = circuit_score(ref, PROTOCOL, "selected")
    result = {
        mode: audit_circuit(host, mode, control) for mode in ("ordinary", "profiled")
    }
    result["same_notebook_across_modes"] = paired_modes(host)
    return result


def check():
    circuits = {host: host_circuits(host) for host in SPEC["order"]}
    for host, order in SPEC["order"].items():
        jobs = [check_job(host, slot) for slot in order]
        assert all(a["end_ns"] <= b["start_ns"] for a, b in pairwise(jobs))
    boards = {day: dated(day) for day in SPEC["dated"]}
    passed = all(
        r[m]["passed"] for r in circuits.values() for m in ("ordinary", "profiled")
    )
    registry = {h: read(HERE / h / "installed.json") for h in SPEC["order"]}
    assert all(
        r["filename"] == "current.ipynb" and r["bytes"] > 0 for r in registry.values()
    )
    dated_pass = all(b["passed"] for b in boards.values())
    earlier = {}
    for day, file in (("2026-04-24", "april.json"), ("2026-07-23", "july.json")):
        result = read(HERE.parent / file)[day]
        earlier[day] = {k: result["trial"][k] for k in ("points", "delivered", "clean")}
        earlier[day]["passed"] = result["passed_score_and_delivery"]
    may = read(HERE.parent / "fresh/results.json")
    fresh = {
        host: {
            **{
                k: may["fresh_" + host]["trial"][k]
                for k in ("points", "delivered", "clean", "game_seconds")
            },
            "clean_win": may["fresh_" + host]["clean_win"],
        }
        for host in SPEC["order"]
    }
    passed_required = passed and dated_pass and all(r["passed"] for r in earlier.values())
    if not passed_required:
        assert all(r["sha256"] == SPEC["selected"] for r in registry.values())
    return {
        "circuits": circuits,
        "boards": boards,
        "prior_dated_boards": earlier,
        "prior_fresh_may": fresh,
        "all_four_circuits_passed": passed,
        "both_dated_boards_passed": dated_pass,
        "failed_required_qualification": not passed_required,
        "installed_after": {h: r["sha256"] for h, r in registry.items()},
    }


if __name__ == "__main__":
    subset = sys.argv[1:]
    report = (
        host_circuits(subset[0])
        if subset and subset[0] in SPEC["order"]
        else dated(subset[0])
        if subset
        else check()
    )
    print(json.dumps(report, indent=2))
