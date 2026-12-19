"""Join notebook writes, collections, original RPCs, returned controls and game pictures."""

import gzip
import json
import runpy
import sys
from hashlib import sha256
from itertools import pairwise
from pathlib import Path

from journal import COLLECTION, COST, GC_LIMIT, WORD, read_slots, restored
from PIL import Image

HERE = Path(__file__).resolve().parent
SHARE = HERE.parent / "practice-cpu-share"
sys.path[:0] = [str(SHARE), str(HERE.parent / "maze-exits")]
# The earlier benchmark checks the complete request ledger, response bytes, official output and cgroup.
legacy = runpy.run_path(str(SHARE / "check.py"))
from maze_pixels import counters

MODES = ("text", "fixed", "fixed", "text")


def collections(raw, bounds, last_handler):
    assert len(raw) == WORD.size + GC_LIMIT * COLLECTION.size
    count = WORD.unpack_from(raw)[0]
    assert 0 < count <= GC_LIMIT
    assert not any(raw[WORD.size + count * COLLECTION.size :])
    spans = []
    pending = None
    previous = bounds[0]
    for i in range(count):
        now, tid, generation, begin = COLLECTION.unpack_from(raw, WORD.size + i * COLLECTION.size)
        assert previous <= now <= bounds[1] and generation in (0, 1, 2) and begin in (0, 1) and tid
        previous = now
        if begin:
            assert pending is None
            pending = (now, tid, generation)
        else:
            assert pending is not None
            start, owner, gen = pending
            assert (owner, gen) == (tid, generation)
            spans.append((start, now, tid, gen))
            pending = None
    # The notebook may be stopped during shutdown after the final measured reply.
    if pending is not None:
        assert pending[0] > last_handler
    return spans


def distribution(values):
    return {
        label: legacy["percentile"](values, p)
        for label, p in (("median", 50), ("p95", 95), ("max", 100))
    }


def trace(folder, job, mode):
    old = legacy["maze"](folder, job)
    config = json.loads((folder / "writer.json").read_bytes())
    assert config == {
        "writer": mode,
        "notebook": json.loads(legacy["IDS"].read_bytes())["candidate"],
    }

    def raw(name):
        return gzip.decompress((folder / name).read_bytes())

    bundle = json.loads(raw("rpc.json.gz"))
    enc = legacy["unpack"](raw("encoder.bin.gz"))
    notebook = bundle["notebook"]
    frames = [row["frame"] for row in notebook]
    costs = read_slots(raw("writes.bin.gz"), COST)
    assert list(costs) == frames
    if mode == "fixed":
        assert restored(raw("notebook.bin.gz"), frames) == notebook
    else:
        assert not (folder / "notebook.bin.gz").exists()

    rec = json.loads((folder / "practice.json").read_bytes())
    displayed = rec["displayed_peak"]
    turn = next(r for r in bundle["turns"] if r["frame"] == displayed["frame"])
    assert sha256((folder / "best.jpg").read_bytes()).hexdigest() == turn["image_sha256"]
    with Image.open(folder / "best.jpg") as im:
        hud = counters(im.convert("RGB"))
    assert all(hud[k] == displayed[k] for k in hud)
    assert (
        displayed["floor"] * displayed["nutrients"] == displayed["score"] == old["pictured_points"]
    )
    gc = collections(
        raw("collections.bin.gz"),
        (job["start"]["monotonic_ns"], job["end"]["monotonic_ns"]),
        enc[frames[-1]][0],
    )
    missing = set(old["missing"])
    metrics = {
        k: [] for k in ("prepare_cpu", "store_cpu", "writer_cpu", "writer_wall", "handler_tail")
    }
    rows = []
    for i, (n, t) in enumerate(zip(notebook, bundle["turns"], strict=True)):
        frame = n["frame"]
        tid, w0, c0, w1, c1, w2, c2 = costs[frame]
        before, base_cpu = n["server_return"]
        done = enc[frame][0]
        assert before <= w0 <= w1 <= w2 <= done
        assert base_cpu <= c0 <= c1 <= c2 and tid > 0
        parts = (w0 - before, w1 - w0, w2 - w1, done - w2)
        assert sum(parts) == done - before
        for k, value in zip(
            metrics, (c1 - c0, c2 - c1, c2 - c0, w2 - w0, done - before), strict=True
        ):
            metrics[k].append(value)
        following = frames[i + 1] if i + 1 < len(frames) else 600
        skipped = [f for f in range(frame + 4, following, 4) if f in missing]
        hits = []
        exchange_gc_ns = 0
        gateway = bundle["gateway"][i]
        for begin, end, owner, gen in gc:
            exchange_gc_ns += max(
                0, min(end, gateway["predict_done"][0]) - max(begin, gateway["request_start"][0])
            )
            overlap = max(0, min(end, done) - max(begin, before))
            if overlap:
                hits.append(
                    {"generation": gen, "same_thread": owner == tid, "ms": round(overlap / 1e6, 4)}
                )
        rows.append(
            {
                "frame": frame,
                "action": [t["tool"], t["params"]],
                "relay_ms": t["relay_ms"],
                "ordinary_profile_ms": {
                    k: round(bundle["agent"][i]["intervals"][k + "_ns"] / 1e6, 4)
                    for k in ("prepare", "ready_to_agent", "agent", "agent_to_return")
                },
                "missing_after": skipped,
                "tail_ms": {
                    k: round(ns / 1e6, 4)
                    for k, ns in zip(
                        ("before_writer", "prepare", "store", "after_writer"), parts, strict=True
                    )
                },
                "writer_cpu_ms": round((c2 - c0) / 1e6, 4),
                "prepare_cpu_ms": round((c1 - c0) / 1e6, 4),
                "store_cpu_ms": round((c2 - c1) / 1e6, 4),
                "notebook_gc_during_exchange_ms": round(exchange_gc_ns / 1e6, 4),
                "collections_overlapping_tail": hits,
            }
        )
    slowest = rows[max(range(len(rows)), key=lambda i: metrics["handler_tail"][i])]
    reference = json.loads((HERE.parent / "maze-july-board-filter/reply.json").read_bytes())[
        "original"
    ]

    def same_right_arrow(turn):
        return (
            turn["image_sha256"] == reference["picture"]
            and [turn["tool"], turn["params"]] == reference["action"]
        )

    matches = []
    for i, current in enumerate(bundle["turns"]):
        if same_right_arrow(current):
            previous = bundle["turns"][i - 1] if i else None
            repeats = bool(
                previous
                and current["frame"] == previous["frame"] + 4
                and same_right_arrow(previous)
            )
            matches.append({"already_seen_at_previous_slot": repeats, **rows[i]})
    return {
        "writer": mode,
        "seed": old["seed"],
        "delivered": old["delivered"],
        "missing": old["missing"],
        "points": old["pictured_points"],
        "reply_bytes": old["reply_bytes"],
        "writer_ns": {k: distribution(x) for k, x in metrics.items()},
        "complete_process_collections": len(gc),
        "turns_with_collection_in_handler_tail": sum(
            bool(r["collections_overlapping_tail"]) for r in rows
        ),
        "slowest_handler_tail": slowest,
        "same_picture_and_arrow_as_delayed_circuit": matches,
        "followed_by_missing": [r for r in rows if r["missing_after"]],
    }


def main():
    from standard_check import verify as standard_trace

    trials = []
    jobs = []
    ledgers = []
    for i, mode in enumerate(MODES, 1):
        name = f"maze-{i}"
        job = json.loads((HERE / (name + ".job.json")).read_bytes())
        trials.append(dict(job=legacy["settings"](job, 100), **trace(HERE / name, job, mode)))
        source = json.loads(gzip.decompress((HERE / name / "rpc.json.gz").read_bytes()))
        ledgers.append(
            [(t["frame"], t["image_sha256"], t["tool"], t["params"]) for t in source["turns"]]
        )
        jobs.append(job)
    assert len({j["unit"] for j in jobs}) == 4 and len({r["seed"] for r in trials}) == 1
    assert all(a["end"]["monotonic_ns"] < b["start"]["monotonic_ns"] for a, b in pairwise(jobs))
    pairs = []
    for a, b in ((0, 1), (3, 2)):
        text, fixed = trials[a], trials[b]
        old = text["writer_ns"]["writer_cpu"]["p95"]
        new = fixed["writer_ns"]["writer_cpu"]["p95"]
        added = fixed["delivered"] - text["delivered"]
        common = 0
        for first, second in zip(ledgers[a], ledgers[b]):
            if first != second:
                break
            common += 1
        pairs.append(
            {
                "text_run": a + 1,
                "fixed_run": b + 1,
                "cpu_reduction_percent": round(100 * (old - new) / old, 2),
                "added_moves": added,
                "identical_starting_pictures_and_controls": common,
                "passed": 4 * new <= 3 * old and added >= 0,
            }
        )
    standard_job = json.loads((HERE / "standard.job.json").read_bytes())
    assert jobs[-1]["end"]["monotonic_ns"] < standard_job["start"]["monotonic_ns"]
    assert standard_job["unit"] not in {j["unit"] for j in jobs}
    reference = standard_trace(HERE / "standard.tar.gz", standard_job)
    assert reference["seed"] == trials[0]["seed"]
    return {
        "trials": trials,
        "pairs": pairs,
        "prefer_fixed_for_this_diagnostic": all(p["passed"] for p in pairs),
        "ordinary_profile_reference": {"job": legacy["settings"](standard_job, 100), **reference},
    }


if __name__ == "__main__":
    print(json.dumps(main(), indent=2))
