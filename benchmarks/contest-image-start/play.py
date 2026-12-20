"""Run the registered episodes from the ordinary practice entry point."""

import json
import os
import subprocess
import sys
import time
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent


def play(project, official, parent, trial, output, protocol_path=None):
    protocol = json.loads((protocol_path or HERE / "protocol.json").read_bytes())
    identities = {"parent": protocol["parent"], "trial": protocol["candidate"]}
    notebooks = {"parent": parent, "trial": trial}
    for role, path in notebooks.items():
        assert sha256(path.read_bytes()).hexdigest() == identities[role]
    env = dict(os.environ, LP_NUM_THREADS="1", POLARS_MAX_THREADS="1")
    jobs = [
        (f"{pair:02}-{role}", role, protocol["game"], protocol["game_seconds"])
        for pair, order in enumerate(protocol["pair_order"], start=1)
        for role in order
    ]
    jobs.append(("ordinary", "trial", "all", 30))
    output.mkdir(parents=True, exist_ok=True)
    for tag, role, games, seconds in jobs:
        episode = output / tag
        receipt = output / (tag + ".json")
        if receipt.exists():
            done = json.loads(receipt.read_bytes())
            assert done["exit"] == 0 and done["notebook"] == identities[role]
            continue
        assert not episode.exists() and not (output / (tag + ".log")).exists()
        cmd = [
            sys.executable,
            str(project / "practice_notebook.py"),
            str(notebooks[role]),
            str(episode),
            "--official",
            str(official),
            "--games",
            games,
            "--minutes",
            str(seconds / 60),
            "--practice-date",
            protocol["date"],
            *protocol["practice_flags"],
        ]
        with (output / (tag + ".log")).open("x") as log:
            start = time.time_ns()
            tick = time.monotonic_ns()
            result = subprocess.run(
                cmd,
                cwd=project,
                env=env,
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
            elapsed = time.monotonic_ns() - tick
            end = time.time_ns()
        marker = episode / "notebook/listening.json"
        data = {
            "tag": tag,
            "role": role,
            "games": games,
            "seconds": seconds,
            "notebook": identities[role],
            "start_unix_ns": start,
            "ready_file_unix_ns": marker.stat().st_mtime_ns
            if marker.is_file()
            else None,
            "end_unix_ns": end,
            "elapsed_ns": elapsed,
            "exit": result.returncode,
        }
        receipt.write_text(json.dumps(data, indent=2) + "\n")
        print(tag, result.returncode, flush=True)
        result.check_returncode()


if __name__ == "__main__":
    play(*(Path(p).resolve() for p in sys.argv[1:]))
