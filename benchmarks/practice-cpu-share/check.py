"""Verify six July game runs and apply the published CPU-share thresholds."""

import gzip
import json
import runpy
import sys
from math import ceil
from pathlib import Path

import polars as pl
from wire import CAPACITY, FRAMES, HEADER, STRIDE, TRAILER

HERE = Path(__file__).resolve().parent
IDS = HERE.parent / "maze-july-board-filter/identity.json"
sys.path.insert(0, str(HERE.parent / "decision-timing/rpc-boundaries"))
import itertools

from join_trace import join

STAGES = (
    "finish_handler_log",
    "before_encoder",
    "encode",
    "encoder_bookkeeping",
    "between_codecs",
    "decode",
    "after_decoder",
    "client_bookkeeping",
    "remaining_client",
)


def unpack(raw):
    assert len(raw) == len(FRAMES) * STRIDE
    rows = {}
    for i, expected in enumerate(FRAMES):
        offset = i * STRIDE
        calls, frame, boundary, start, end, length = HEADER.unpack_from(raw, offset)
        if not calls:
            assert not any(raw[offset : offset + STRIDE])
            continue
        assert calls == 1 and frame == expected and length <= CAPACITY
        pos = offset + HEADER.size
        (leave,) = TRAILER.unpack_from(raw, offset + STRIDE - TRAILER.size)
        rows[frame] = (boundary, start, end, leave, raw[pos : pos + length])
    return rows


def stages(gateway, notebook, encode, decode):
    sent, e0, e1, ready, data = encode
    received, d0, d1, logged, delivered = decode
    assert data == delivered
    points = [
        notebook["server_return"][0],
        sent,
        e0,
        e1,
        ready,
        d0,
        d1,
        received,
        logged,
        gateway["client_return"][0],
    ]
    intervals = [b - a for a, b in itertools.pairwise(points)]
    assert min(intervals) >= 0 and sum(intervals) == points[-1] - points[0]
    return dict(zip(STAGES, intervals, strict=True))


def settings(record, weight):
    assert record["exit"] == 0 and record["uid"] == 1000
    assert record["parent"] == "/user.slice/user-1000.slice" and record["unit"].endswith(".service")
    assert record["notebook_sha256"] == json.loads(IDS.read_bytes())["candidate"]
    for snap in (record["start"], record["end"]):
        assert (
            snap["cpu_weight"] == weight
            and snap["cpu_max"] == "max 100000"
            and snap["affinity"] == [0, 1, 2, 3]
        )
    a, b = record["start"], record["end"]
    elapsed = b["monotonic_ns"] - a["monotonic_ns"]
    assert elapsed > 0
    ticks = [y - x for x, y in zip(a["cpu_ticks"][:8], b["cpu_ticks"][:8], strict=True)]
    assert min(ticks) >= 0 and sum(ticks) > 0

    def pressure(snap):
        return int(snap["guest_cpu_pressure"].splitlines()[0].rsplit("total=", 1)[1])

    def usage(snap):
        return int(dict(line.split() for line in snap["job_cpu_stat"].splitlines())["usage_usec"])

    return {
        "weight": weight,
        "wall_seconds": round(elapsed / 1e9, 2),
        "job_cpu_seconds": round((usage(b) - usage(a)) / 1e6, 2),
        "guest_cpu_busy_percent": round(100 * (1 - (ticks[3] + ticks[4]) / sum(ticks)), 2),
        "guest_cpu_pressure_percent": round((pressure(b) - pressure(a)) * 100_000 / elapsed, 2),
    }


def percentile(samples, p):
    return sorted(samples)[ceil(len(samples) * p / 100) - 1]


def maze(folder, record):
    read = lambda name: json.loads((folder / name).read_bytes())
    original = json.loads(gzip.decompress((folder / "rpc.json.gz").read_bytes()))
    checked = join(original)
    receipt = read("practice.json")
    [official] = read("gga_run_details.json")["per_game_results"]
    ids = json.loads(IDS.read_bytes())
    assert receipt["notebook_sha256"] == original["receipt"]["notebook_sha256"] == ids["candidate"]
    assert receipt["source_sha256"] == ids["candidate_agent"] and receipt["practice_date"] == "2026-07-23"
    assert (
        receipt["practice_request_builder"] == "reuse-tool-catalog"
        and receipt["game_s"] == official["elapsed_s"] == 30
    )
    assert receipt["wall_capped_s"] is None and official["game_id"] == receipt["game"] == "blarglike"
    assert receipt["seed"] == official["seed"] and official["status"] == "ok"
    assert not any(official[k] for k in ("action_errors", "dropped"))
    assert not any(official["cadence_stats"][k] for k in ("refused", "dropped", "replaced"))
    assert (
        checked["decisions"]
        == receipt["steps"]
        == official["steps"]
        == official["cadence_stats"]["replies"]
    )
    assert len(checked["missing"]) == receipt["decision_grid"]["unobserved_points"]
    assert pl.read_parquet(folder / "submission.parquet").to_dicts() == [receipt["gateway_row"]]
    encoder, decoder = [
        unpack(gzip.decompress((folder / (s + ".bin.gz")).read_bytes())) for s in ("encoder", "decoder")
    ]
    assert encoder.keys() == decoder.keys() == {r["frame"] for r in original["turns"]}
    waits, lengths, rows = [], [], []
    for i, (g, n, t) in enumerate(
        zip(original["gateway"], original["notebook"], original["turns"], strict=True)
    ):
        f = t["frame"]
        assert (
            record["start"]["monotonic_ns"]
            < g["request_start"][0]
            < g["predict_done"][0]
            < record["end"]["monotonic_ns"]
        )
        if i:
            assert t["previous"]["ok"] and t["previous"]["tool"] == original["turns"][i - 1]["tool"]
        times = stages(g, n, encoder[f], decoder[f])
        # Measure from the underlying codec's actual return. This includes the
        # small, separately timed write to the optional in-memory journal.
        waits.append(times["encoder_bookkeeping"] + times["between_codecs"])
        lengths.append(len(encoder[f][-1]))
        rows.append(
            {
                "frame": f,
                "tool": t["tool"],
                "params": t["params"],
                "bytes": lengths[-1],
                "relay_ms": t["relay_ms"],
                "missing_after": checked["rows"][i]["missing_after"],
                "stages_ms": {key: round(ns / 1e6, 3) for key, ns in times.items()},
            }
        )
    # Coverage over the whole returned-message interval and rounded times for display only.
    return {
        "seed": receipt["seed"],
        "delivered": checked["decisions"],
        "missing": checked["missing"],
        "pictured_points": receipt["displayed_peak"]["score"],
        "reply_bytes": [min(lengths), max(lengths)],
        "between_codecs_p95_ns": percentile(waits, 95),
        "between_codecs_ms": {str(p): round(percentile(waits, p) / 1e6, 3) for p in (50, 95, 100)},
        "longest_between_codecs": rows[waits.index(max(waits))],
        "slowest_relay": max(rows, key=lambda r: r["relay_ms"]),
        "followed_by_missing": [r for r in rows if r["missing_after"]],
    }


def rejects(call):
    try:
        call()
    except (ValueError, AssertionError):
        return
    raise AssertionError("Corrupted evidence was accepted")


def circuit_clocks(folder, job):
    """Bind each circuit to its enclosing service and the original picture/action ledger."""
    raw = json.loads(gzip.decompress((folder / "circuit.json.gz").read_bytes()))
    clocks = json.loads(gzip.decompress((folder / "clocks.json.gz").read_bytes()))
    assert set(clocks) == set(raw["order"])
    sessions = set()
    result = {}
    for name in raw["order"]:
        delays = []
        frames = raw["games"][name]["turns"]
        for row, clock in zip(frames, clocks[name], strict=True):
            assert clock["ok"] and (clock["frame"], clock["seconds"]) == (row["frame"], row["seconds"])
            agent, spans = clock["agent_clock"], clock["intervals"]
            sessions.add(agent["session"])
            assert (
                job["start"]["monotonic_ns"]
                < agent["start_ns"]
                <= agent["end_ns"]
                < job["end"]["monotonic_ns"]
            )
            assert agent["end_ns"] - agent["start_ns"] == clock["agent_wall_ns"] == spans["agent_ns"]
            ordered = [
                spans[key]
                for key in ("prepare_ns", "ready_to_agent_ns", "agent_ns", "agent_to_return_ns")
            ]
            assert min(ordered) >= 0 and sum(ordered) == spans["elapsed_ns"]
            assert abs(spans["elapsed_ns"] / 1e6 - row["relay_ms"]) <= 0.000501
            if "following_gap" in clock:
                delays.append(
                    {
                        "frame": row["frame"],
                        "tool": row["tool"],
                        "params": row["params"],
                        "missed": clock["following_gap"]["count"],
                        "relay_ms": row["relay_ms"],
                        "player_ms": round(spans["agent_ns"] / 1e6, 3),
                        "after_player_ms": round(spans["agent_to_return_ns"] / 1e6, 3),
                    }
                )
        result[name] = delays
    assert len(sessions) == 1
    return result


def main():
    verify_circuit = runpy.run_path(str(HERE.parent / "maze-next-refill/circuit.py"))["check"]
    circuits, mazes, jobs = [], [], []
    for w in (100, 300):
        name = "circuit-" + str(w)
        record = json.loads((HERE / (name + ".job.json")).read_bytes())
        jobs.append(record)
        data = verify_circuit(HERE / name, IDS)
        gaps = circuit_clocks(HERE / name, record)
        report = {}
        for game, r in data["games"].items():
            assert not any(
                r[k]
                for k in ("errors", "refused", "dropped", "official_errors", "official_drops", "replaced")
            )
            report[game] = {k: r[k] for k in ("seed", "delivered", "missing", "value", "unit")}
            report[game]["late_turns"] = gaps[game]
        circuits.append({"job": settings(record, w), "delivered": data["delivered"], "games": report})
    for i, w in enumerate((100, 300, 300, 100), 1):
        name = "maze-" + str(i)
        record = json.loads((HERE / (name + ".job.json")).read_bytes())
        jobs.append(record)
        mazes.append(dict(job=settings(record, w), **maze(HERE / name, record)))
    assert len({r["unit"] for r in jobs}) == 6
    assert all(a["end"]["monotonic_ns"] < b["start"]["monotonic_ns"] for a, b in itertools.pairwise(jobs))
    assert {r["seed"] for r in mazes} == {r["games"]["blarglike"]["seed"] for r in circuits}
    for game in circuits[0]["games"]:
        assert circuits[0]["games"][game]["seed"] == circuits[1]["games"][game]["seed"]
    pairs = []
    for a, b in ((0, 1), (3, 2)):
        normal, weighted = mazes[a], mazes[b]
        base, trial = normal["between_codecs_p95_ns"], weighted["between_codecs_p95_ns"]
        pairs.append(
            {
                "control_run": a + 1,
                "weighted_run": b + 1,
                "added_moves": weighted["delivered"] - normal["delivered"],
                "p95_reduction_percent": round(100 * (base - trial) / base, 2),
                "passed": weighted["delivered"] > normal["delivered"] and 5 * trial <= 4 * base,
            }
        )
    raw = bytearray(gzip.decompress((HERE / "maze-1/encoder.bin.gz").read_bytes()))
    f = mazes[0]["slowest_relay"]["frame"]
    offset = FRAMES.index(f) * STRIDE
    raw[offset] = 2
    rejects(lambda: unpack(raw))
    rejects(lambda: settings(jobs[0], 300))
    row_g, row_n = {"client_return": [11]}, {"server_return": [1]}
    enc = (2, 3, 4, 5, b"a")
    dec = (8, 6, 7, 9, b"a")
    stages(row_g, row_n, enc, dec)
    rejects(lambda: stages(row_g, row_n, enc, (*dec[:-1], b"b")))
    rejects(lambda: stages(row_g, row_n, enc, (8, 4, 7, 9, b"a")))
    return {
        "circuits": circuits,
        "mazes": mazes,
        "pairs": pairs,
        "adopt_local_weight_300": all(p["passed"] for p in pairs)
        and circuits[1]["delivered"] > circuits[0]["delivered"],
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
