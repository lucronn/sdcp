"""Play through the installed registry link and capture its identity before and after the game."""
import json
from pathlib import Path
from runpy import run_path
import sys


def play(host, project, kit, output, harness, snapshot_script, rebuilt):
    snap = run_path(str(snapshot_script))["snapshot"]
    before = snap(project, host, "pointer-paddle", rebuilt)
    link = project / "runs/verified-notebooks/current.ipynb"
    run_path(str(harness / "play.py"))["play"](project, kit, link, output, "court_a", 0.5, "2026-12-19")
    run_path(str(harness / "pack.py"))["pack"](output, output.with_suffix(".tar.xz"))
    after = snap(project, host, "pointer-paddle", rebuilt)
    assert before == after
    receipt = json.loads((output / "practice.json").read_bytes())
    assert after["current"] == receipt["notebook_sha256"] and receipt["steps"] == 149
    return after


if __name__ == "__main__":
    host, *args = sys.argv[1:]
    proof = play(host, *[Path(x).resolve() for x in args])
    Path(args[2]).with_suffix(".json").write_text(json.dumps(proof, indent=2) + "\n")
