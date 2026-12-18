"""Reconcile original organizer files and keep the fields used in the decision-grid report."""

import gzip
from hashlib import sha256
import json
from pathlib import Path
import sys
import polars as pl


def pack(run, dest):
    receipt = json.loads((run / "practice.json").read_bytes())
    details = json.loads((run / "gga_run_details.json").read_bytes())[
        "per_game_results"
    ]
    parquet = pl.read_parquet(run / "submission.parquet").to_dicts()
    assert len(details) == 1 and details[0]["status"] == "ok"
    assert details[0]["steps"] == receipt["steps"] and parquet == [
        receipt["gateway_row"]
    ]
    assert (
        json.loads((run / "notebook/listening.json").read_bytes())["notebook_sha256"]
        == receipt["notebook_sha256"]
    )
    assert (
        sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
        == receipt["source_sha256"]
    )
    pictured = json.loads((run / "best.json").read_bytes())
    assert pictured == receipt["displayed_peak"]
    peak = dict(pictured, sha256=sha256((run / "best.jpg").read_bytes()).hexdigest())
    if "practice_score" in receipt:
        assert receipt["practice_score"]["value"] == peak["score"]
        assert receipt["practice_score"]["picture"]["sha256"] == peak["sha256"]
    turns = []
    for line, stamp in zip(
        (run / "turns.jsonl").read_bytes().splitlines(),
        (run / "decision-timings.jsonl").read_bytes().splitlines(),
        strict=True,
    ):
        t, c = json.loads(line), json.loads(stamp)
        assert c["ok"] and (t["frame"], t["seconds"], t["relay_ms"]) == (
            c["frame"],
            c["seconds"],
            c["relay_ms"],
        )
        if t["seconds"] <= 12:
            assert (
                sha256(
                    (run / "opening" / f"{t['frame']:05d}.jpg").read_bytes()
                ).hexdigest()
                == t["image_sha256"]
            )
        v = {
            k: t[k]
            for k in (
                "frame",
                "fps",
                "grid_frames",
                "seconds",
                "image_sha256",
                "tool",
                "params",
                "previous",
                "relay_ms",
            )
        }
        v.update(
            hud=t.get("hud"),
            agent_cpu_ns=c["agent_thread_cpu_ns"],
            agent_wall_ns=c["agent_wall_ns"],
        )
        turns.append(v)
    assert len(turns) == receipt["steps"]
    fields = (
        "practice_date",
        "game",
        "game_s",
        "seed",
        "opening_layout",
        "decision_grid",
        "steps",
        "notebook_sha256",
        "source_sha256",
        "agent_errors",
        "refused",
        "dropped",
        "wall_capped_s",
        "gateway_row",
    )
    public = {k: receipt[k] for k in fields}
    public["peak_picture"] = peak
    public["builder"] = receipt.get("practice_request_builder", "stock")
    sources = {
        f: sha256((run / f).read_bytes()).hexdigest()
        for f in (
            "turns.jsonl",
            "decision-timings.jsonl",
            "practice.json",
            "submission.parquet",
            "gga_run_details.json",
        )
    }
    data = dict(receipt=public, parquet=parquet, sources=sources, turns=turns)
    dest.write_bytes(
        gzip.compress(json.dumps(data, separators=(",", ":")).encode(), mtime=0)
    )
    print(run.name, len(turns), public["decision_grid"]["missed_points"])


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
