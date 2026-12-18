"""Bind compact public ledgers to the selected notebook, organizer outcome and original pictures."""
from hashlib import sha256
import gzip
import json
from pathlib import Path
import sys

import polars as pl


def read(path):
    return json.loads(path.read_bytes())


def pack(run, output):
    receipt = read(run / "practice.json")
    notebook = read(run / "notebook/listening.json")["notebook_sha256"]
    source = sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    assert (notebook, source) == (receipt["notebook_sha256"], receipt["source_sha256"])
    parquet = pl.read_parquet(run / "submission.parquet").to_dicts()
    assert parquet == [receipt["gateway_row"]]
    official = read(run / "gga_run_details.json")["per_game_results"][0]
    assert official["game_id"] == "blarglike" and official["status"] == "ok" and official["steps"] == receipt["steps"]
    rows = [json.loads(l) for l in (run / "turns.jsonl").read_bytes().splitlines()]
    times = [json.loads(l) for l in (run / "decision-timings.jsonl").read_bytes().splitlines()]
    turns = []
    for row, timing in zip(rows, times, strict=True):
        assert (row["frame"], row["seconds"], row["relay_ms"]) == (timing["frame"], timing["seconds"], timing["relay_ms"])
        assert timing["ok"] and row["image_bytes"] > 0
        turns.append({k: row.get(k) for k in ("frame", "seconds", "image_sha256", "tool", "params", "previous",
                                               "grid_frames", "maze_tiles", "hud", "relay_ms")})
    assert len(turns) == receipt["steps"]
    fields = ("practice_date", "opening_layout", "game_s", "seed", "steps", "wall_capped_s", "agent_errors",
              "refused", "dropped", "practice_score", "gateway_row", "notebook_sha256", "source_sha256")
    choices_file = run / "notebook/battery-choices.jsonl"
    choices = [json.loads(l) for l in choices_file.read_bytes().splitlines()] if choices_file.exists() else []
    if "trial" in run.name:
        assert choices_file.exists()
    result = dict(receipt={f: receipt[f] for f in fields}, decisions=turns, choices=choices, parquet=parquet)
    output.write_bytes(gzip.compress(json.dumps(result, separators=(",", ":")).encode(), mtime=0))


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:]))
