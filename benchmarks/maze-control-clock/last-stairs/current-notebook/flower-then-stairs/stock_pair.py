"""Test both downloaded notebooks on native Ubuntu, both save layouts, and four stock games."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[3]
sys.path.insert(0, str(HERE.parent))
from linux import build, read
sys.path.insert(0, str(BENCH / "submission-output/selected-notebook"))
from report import summarize


def save(path, data):
    path.write_text(json.dumps(data, indent=2, allow_nan=False) + "\n")


def measure(evidence, *, study=HERE):
    ids = read(study / "builds.json")
    label = "flower_then_stairs" if study == HERE else "early_reader"
    roles = ("release", "trial")
    reports = {}
    suites = {}
    for role in roles:
        test_log = (evidence / (role + "-tests.log")).read_text()
        count = re.search(r"^Ran (\d+) tests? in ", test_log, re.MULTILINE)
        suites[role] = int(count[1]) if count else None
        expected = 759 if role == "release" else read(study / "package.json")["installed_tests"]
        assert suites[role] == expected
        assert test_log.rstrip().endswith("OK") and "skipped" not in test_log
        reports[role] = summarize(evidence / role, ids[role]["notebook"],
                                  evidence / "saves" if role == "trial" else None)
    outcomes = {}
    for name in reports["release"]["games"]:
        before, after = [reports[role]["games"][name] for role in roles]
        assert before["seed"] == after["seed"]
        controls = []
        for role in roles:
            path = evidence / role / "games" / name / "turns.jsonl"
            with path.open() as turns:
                controls.append({r["frame"]: (r["tool"], r["params"], r["image_sha256"]) for r in map(json.loads, turns)})
        shared = sorted(controls[0].keys() & controls[1].keys())
        match = sum(controls[0][f][:2] == controls[1][f][:2] for f in shared)
        pictures = sum(controls[0][f][2] == controls[1][f][2] for f in shared)
        complete = (shared == list(range(4, 600, 4)) and all(
            report["seconds"] == 30 and report["replies"] == 149 and report["pictures"] == 600
            and not report["missing_frames"] and not report["problems"] and not any(report["errors"].values())
            for report in (before, after)))
        outcomes[name] = {"complete": complete, "matching_controls": match, "matching_pictures": pictures,
                          "current": before, label: after}
    compatible = all(row["complete"] and ((study == HERE and name == "blarglike") or row["matching_controls"] == 149)
                     for name, row in outcomes.items())
    return {"suites": suites, "notebooks": {role: ids[role]["notebook"] for role in roles},
            "saves": reports["trial"]["saves"], "games": outcomes, "compatible": compatible}


def execute(root, evidence, *, study=HERE, control=HERE.parent / "release.json", assessor=measure):
    root.mkdir(parents=True)
    evidence.mkdir(parents=True)
    build(root, study=study, control=control)
    ids = read(study / "builds.json")
    for role, folder in (("release", "released"), ("trial", "trial")):
        stage = root / folder
        with (evidence / (role + "-tests.log")).open("w") as log:
            subprocess.run([sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                           cwd=stage / "source", env={**os.environ, "PYTHONPATH": str(stage / "kit")},
                           stdout=log, stderr=subprocess.STDOUT, check=True)
    trial = root / "trial"
    subprocess.run(["sudo", "install", "-d", "-o", str(os.getuid()), "-g", str(os.getgid()), "/kaggle"], check=True)
    subprocess.run(["sudo", "install", "-m", "0444", trial / "sdcp-contest.ipynb", "/entry.ipynb"], check=True)
    subprocess.run([sys.executable, BENCH / "four-color-memory/sequences/save_layouts.py", trial,
                    evidence / "saves", "--notebook-sha256", ids["trial"]["notebook"], "--expected-helpers",
                    *read(study / "package.json")["native_helpers"]], check=True)

    for role, folder in (("release", "released"), ("trial", "trial")):
        stage = root / folder
        raw = root / (role + "-circuit")
        result = subprocess.run([sys.executable, "-u", stage / "source/practice_notebook.py",
                                 stage / "sdcp-contest.ipynb", raw, "--official", stage / "kit",
                                 "--games", "all", "--minutes", ".5", "--practice-date", "2026-12-23",
                                 "--practice-seed-salt", "maze-flower-route", "--hash-frames"], check=False)
        if result.returncode and not (raw / "submission.parquet").exists():
            result.check_returncode()
        files = ["practice.json", "gga_run_details.json", "submission.parquet", "notebook/server.log",
                 "notebook/listening.json"]
        for episode in read(raw / "practice.json")["episodes"]:
            base = Path(episode["evidence_directory"])
            files.append(str(base / "turns.jsonl"))
            files.extend(str(image.relative_to(raw)) for image in (raw / base).glob("*peak.jpg"))
        for name in files:
            target = evidence / role / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(raw / name, target)
        save(evidence / (role+"-stage.json"), read(stage / "stage.json"))
    save(evidence / "host.json", {"os": platform.system(), "machine": platform.machine(),
                                  "run": os.getenv("GITHUB_RUN_ID")})
    report = assessor(evidence, study=study)
    save(evidence / "comparison.json", report)
    print(report["suites"], report["compatible"], flush=True)


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--study", type=Path, default=HERE)
    a = p.parse_args()
    if a.work:
        execute(a.work.resolve(), a.evidence.resolve(), study=a.study.resolve())
    else:
        assert measure(a.evidence.resolve(), study=a.study.resolve()) == read(a.evidence / "comparison.json")
