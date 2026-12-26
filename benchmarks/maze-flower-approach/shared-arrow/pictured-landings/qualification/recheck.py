"""Re-audit the original October 19 Ubuntu games without starting a listener or another game."""

import argparse
import os
from pathlib import Path
import subprocess
import sys

from native import HERE, PINS, read, save, stage


def recheck(original, work):
    out = work / "evidence"
    out.mkdir(parents=True)
    provenance = read(original / "environment.json")
    operations = read(original / "operations.json")
    if provenance["case"] != "oct19" or any(operations[r] != {"play": 0, "audit": 1} for r in PINS):
        raise ValueError("Expected the two original October 19 games with the missing opening receipt")
    (work / "games").symlink_to(original / "games", target_is_directory=True)
    answer = {}
    for role in PINS:
        assert read(original / "games" / role / "practice.json")["opening_layout"] is None
        pkg = stage(work, role)
        assert read(pkg / "stage.json") == read(original / (role + "-stage.json"))
        subprocess.run([sys.executable, HERE / "native.py", "audit", work, "oct19", role], check=True)
        report = read(work / "records" / role / "audit.json")
        answer[role] = {
            "notebook": report["notebook"],
            "decisions": report["matched_actions"],
            "opening": report["opening"],
            "peak": report["pictured_peak"],
        }
    assert answer["trial"]["opening"] == answer["parent"]["opening"]
    save(
        out / "recheck.json",
        {
            "original_run": provenance["run_id"],
            "original_operations": operations,
            "replay_run": os.environ.get("GITHUB_RUN_ID"),
            "results": answer,
        },
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("original", type=Path)
    cli.add_argument("work", type=Path)
    args = cli.parse_args()
    recheck(args.original.resolve(), args.work.resolve())
