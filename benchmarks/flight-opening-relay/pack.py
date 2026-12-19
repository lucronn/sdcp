"""Collect the original receipts and first pictures from one completed ordinary practice."""
from hashlib import sha256
import json
from pathlib import Path
import sys
import tarfile


def pack(run, output):
    details = json.loads((run / "gga_run_details.json").read_bytes())
    games = [r["game_id"] for r in details["per_game_results"]]
    assert games and len(set(games)) == len(games)
    with tarfile.open(output, "x:gz", compresslevel=6) as out:
        def add(path, name):
            out.add(path, arcname=name, recursive=False)
        for name in ("gga_run_details.json", "submission.parquet"):
            add(run / name, name)
        ready = json.loads((run / "notebook/listening.json").read_bytes())
        for game in games:
            root = run if len(games) == 1 else run / "games" / game
            reported = json.loads((root / "practice.json").read_bytes())
            assert ready["notebook_sha256"] == reported["notebook_sha256"]
            assert sha256((run / "notebook/agent.py").read_bytes()).hexdigest() == reported["source_sha256"]
            for name in ("turns.jsonl", "decision-timings.jsonl", "practice.json"):
                add(root / name, game + "/" + name)
        root = run if len(games) == 1 else run / "games/asteroid_capitalist"
        add(root / "opening/00004.jpg", "opening.jpg")
        add(run / "notebook/agent-timings.jsonl", "agent-timings.jsonl")


if __name__ == "__main__":
    pack(*map(Path, sys.argv[1:3]))
