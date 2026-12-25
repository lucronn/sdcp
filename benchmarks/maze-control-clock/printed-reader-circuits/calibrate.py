"""Check the installed report with an ordinary race and two known 450 ms pauses on Linux."""
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import sys

from circuits import BENCH, CANDIDATE, read
from build import build

sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage


def run(root):
    evidence = root / "evidence"
    evidence.mkdir(parents=True)
    original = root / "public"
    stage(original, notebook_release=read(CANDIDATE / "release.json"), keep_source_archive=True)
    kit, built = original / "kit", root / "built"
    package = build(original / "practice-source.tar.gz", kit, built)
    for name in ("package.json", "installed-tests.txt", "practice-source.tar.gz"):
        shutil.copyfile(built / name, evidence / name)
    project, book = built / "installed", built / "sdcp-contest.ipynb"
    clocks = BENCH / "decision-timing/missed-reply-clocks/delayed_game.py"
    outcome = {}
    for label, prep, player in (("clean", -2, -1), ("paused", 64, 128)):
        work = root / label
        subprocess.run([sys.executable, clocks, project, kit, book, work, "--game", "off_line",
                        "--day", "2026-07-23", "--salt", "clock-budget-check", "--minutes", ".18",
                        "--prepare-frame", str(prep), "--player-frame", str(player)], check=True)
        dest = evidence / label
        dest.mkdir()
        for name in ("practice.json", "gga_run_details.json", "submission.parquet", "notebook/listening.json"):
            (dest / name).parent.mkdir(exist_ok=True)
            shutil.copyfile(work / name, dest / name)
        episode = read(dest / "practice.json")
        raw = (work / episode["evidence_directory"] / "turns.jsonl").read_bytes()
        (dest / "turns.jsonl.gz").write_bytes(gzip.compress(raw, mtime=0))
        record, = read(dest / "gga_run_details.json")["per_game_results"]
        assert record["status"] == "ok" and not record["action_errors"] and not record["dropped"]
        assert episode["notebook_sha256"] == package["notebook"]
        outcome[label] = dict(report=episode["missed_decision_budget"], turns=episode["steps"], seed=episode["seed"],
                              opening=json.loads(raw.splitlines()[0])["image_sha256"])
    assert all(outcome["clean"][k] == outcome["paused"][k] for k in ("seed", "opening"))
    gaps = {r["frame"]: r for r in outcome["paused"]["report"]["replies"]}
    checks = dict(preparation_delay=gaps.get(64, {}).get("intervals_ns", {}).get("prepare_ns", 0) > 400_000_000,
                  player_delay=gaps.get(128, {}).get("intervals_ns", {}).get("agent_ns", 0) > 400_000_000,
                  missed_outside_callback=any(d["outside_callback_exhausts_budget"] for d in gaps.get(64, {}).get("deadlines", [])),
                  inside_callback_without_thread_cpu=any(d["without_thread_cpu_exhausts_budget"] and not d["outside_callback_exhausts_budget"]
                                                         for d in gaps.get(128, {}).get("deadlines", [])))
    outcome["checks"] = checks
    (evidence / "calibration.json").write_text(json.dumps(outcome, indent=2) + "\n")
    assert all(checks.values()), checks


if __name__ == "__main__":
    run(Path(sys.argv[1]).resolve())
