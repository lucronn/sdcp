"""Export a dated organizer practice ledger and its unaltered attempt pictures."""

import argparse
import gzip
import json
from hashlib import sha256
from pathlib import Path


def write(run, output):
    practice = json.loads((run / "practice.json").read_bytes())
    ready = json.loads((run / "notebook/listening.json").read_bytes())
    assert practice["notebook_sha256"] == ready["notebook_sha256"]
    assert (
        practice["source_sha256"]
        == sha256((run / "notebook/agent.py").read_bytes()).hexdigest()
    )
    attempts = practice["maze_attempts"]
    dest = output / "pictures"
    dest.mkdir(parents=True, exist_ok=True)
    for attempt in attempts:
        for role in ("opening", "peak", "depletion"):
            event = attempt.get(role)
            if event:
                data = (run / event["image"]).read_bytes()
                digest = sha256(data).hexdigest()
                assert digest == event["sha256"]
                (dest / (digest + ".jpg")).write_bytes(data)
    fields = (
        "frame",
        "seconds",
        "tool",
        "params",
        "previous",
        "grid_frames",
        "fps",
        "image_sha256",
        "hud",
        "maze_tiles",
        "arrow_feedback",
        "floor_transition",
        "agent_error",
    )
    turns = []
    for line in (run / "turns.jsonl").read_bytes().splitlines():
        t = json.loads(line)
        turns.append({k: t[k] for k in fields if k in t})
    keys = (
        "game",
        "practice_date",
        "game_s",
        "seed",
        "steps",
        "decision_grid",
        "raw_score",
        "gateway_row",
        "notebook_sha256",
        "source_sha256",
        "agent_errors",
        "refused",
        "dropped",
        "practice_score",
        "maze_retry_scores",
    )
    record = {
        "practice": {k: practice[k] for k in keys},
        "served": ready["notebook_sha256"],
        "official": json.loads((run / "gga_run_details.json").read_bytes())[
            "per_game_results"
        ],
        "attempts": attempts,
        "turns": turns,
    }
    (output / "run.json.gz").write_bytes(
        gzip.compress(json.dumps(record, separators=(",", ":")).encode(), mtime=0)
    )
    (output / "submission.parquet").write_bytes(
        (run / "submission.parquet").read_bytes()
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    write(args.run, args.output)
