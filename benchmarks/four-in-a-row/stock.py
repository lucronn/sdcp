"""Play both published notebooks on the four standard games and compare every delivered turn."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import platform
import re
import shutil
import subprocess
import sys

from build import install_helpers

HERE = Path(__file__).resolve().parent
BENCH = HERE.parent
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage

sys.path.insert(0, str(BENCH / "submission-output/selected-notebook"))
from report import summarize


def read(path):
    return json.loads(path.read_bytes())


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def measure(evidence):
    host = read(evidence / "host.json")
    pins = read(HERE / "notebooks.json")
    suites = {}
    arms = {}
    turns = {}
    for role in ("control", "trial"):
        installed = read(evidence / (role + "-stage.json"))
        assert installed["verified_files"] == 102 and all(
            installed[k] == pins[role][k] for k in ("agent", "source", "notebook")
        )
        log = (evidence / (role + "-tests.log")).read_text()
        match = re.search(r"^Ran (\d+) tests? in ", log, re.M)
        assert match and "skipped" not in log and log.rstrip().endswith("OK")
        suites[role] = int(match[1])
        folder = evidence / role
        saves = (
            evidence / "saves"
            if host["system"] == "Linux" and role == "trial"
            else None
        )
        arms[role] = summarize(folder, pins[role]["notebook"], saves)
        turns[role] = {}
        for game in arms[role]["games"]:
            path = folder / "games" / game / "turns.jsonl"
            turns[role][game] = {
                r["frame"]: (r["tool"], r["params"], r["image_sha256"])
                for r in map(json.loads, path.read_bytes().splitlines())
            }
    assert suites == {
        "control": 775,
        "trial": read(HERE / "package.json")["installed_tests"],
    }
    results = {}
    for game in arms["control"]["games"]:
        before, after = [arms[r]["games"][game] for r in ("control", "trial")]
        assert before["seed"] == after["seed"]
        a, b = [turns[r][game] for r in ("control", "trial")]
        common = a.keys() & b.keys()
        checked = all(
            v["seconds"] == 30
            and v["replies"] == 149
            and v["pictures"] == 600
            and not any(v["errors"].values())
            and not v["missing_frames"]
            and not v["problems"]
            for v in (before, after)
        )
        results[game] = dict(
            complete=checked,
            matching_moves=sum(a[f][:2] == b[f][:2] for f in common),
            matching_pictures=sum(a[f][2] == b[f][2] for f in common),
            control=before,
            trial=after,
        )
    valid = all(v["complete"] and v["matching_moves"] == 149 for v in results.values())
    saved = arms["trial"].get("saves", {})
    if host["system"] == "Linux":
        valid = valid and set(saved) == {"flat", "nested"}
    return dict(
        games=results,
        saves=saved,
        host=host,
        suites=suites,
        compatible=bool(valid),
        notebooks={k: v["notebook"] for k, v in pins.items()},
    )


def play(work, evidence, linux_saves):
    if not read(HERE / "qualification.json")["eligible_for_stock"]:
        raise ValueError("The registered board results did not qualify")
    if linux_saves != (platform.system() == "Linux"):
        raise ValueError("The Linux check includes both notebook saves")
    work.mkdir(parents=True, exist_ok=False)
    evidence.mkdir(parents=True, exist_ok=False)
    pins = read(HERE / "notebooks.json")
    save(
        evidence / "host.json",
        dict(
            system=platform.system(),
            machine=platform.machine(),
            run=os.getenv("GITHUB_RUN_ID"),
        ),
    )
    for role in ("control", "trial"):
        arm = work / role
        stage(arm, notebook_release=pins[role])
        install_helpers(arm)
        shutil.copyfile(arm / "stage.json", evidence / (role + "-stage.json"))
        with (evidence / (role + "-tests.log")).open("w") as log:
            subprocess.run(
                [sys.executable, "-m", "unittest", "discover", "-s", "tests"],
                cwd=arm / "source",
                env={**os.environ, "PYTHONPATH": str(arm / "kit")},
                stdout=log,
                stderr=subprocess.STDOUT,
                check=True,
            )
        if role == "trial" and linux_saves:
            subprocess.run(
                [
                    "sudo",
                    "install",
                    "-d",
                    "-o",
                    str(os.getuid()),
                    "-g",
                    str(os.getgid()),
                    "/kaggle",
                ],
                check=True,
            )
            subprocess.run(
                [
                    "sudo",
                    "install",
                    "-m",
                    "0444",
                    arm / "sdcp-contest.ipynb",
                    "/entry.ipynb",
                ],
                check=True,
            )
            subprocess.run(
                [
                    sys.executable,
                    BENCH / "four-color-memory/sequences/save_layouts.py",
                    arm,
                    evidence / "saves",
                    "--notebook-sha256",
                    pins[role]["notebook"],
                    "--expected-helpers",
                    *read(HERE / "package.json")["native_helpers"],
                ],
                check=True,
            )
        raw = work / (role + "-games")
        result = subprocess.run(
            [
                sys.executable,
                "-u",
                arm / "source/practice_notebook.py",
                arm / "sdcp-contest.ipynb",
                raw,
                "--official",
                arm / "kit",
                "--games",
                "all",
                "--minutes",
                ".5",
                "--practice-date",
                "2026-12-23",
                "--practice-seed-salt",
                "maze-flower-route",
                "--hash-frames",
            ]
        )
        if result.returncode and not (raw / "submission.parquet").exists():
            result.check_returncode()
        paths = [
            Path(n)
            for n in (
                "practice.json",
                "gga_run_details.json",
                "submission.parquet",
                "notebook/listening.json",
                "notebook/server.log",
            )
        ]
        for ep in read(raw / "practice.json")["episodes"]:
            folder = Path(ep["evidence_directory"])
            paths.append(folder / "turns.jsonl")
            paths.extend(p.relative_to(raw) for p in (raw / folder).glob("*peak.jpg"))
        for path in paths:
            dest = evidence / role / path
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(raw / path, dest)
    value = measure(evidence)
    save(evidence / "comparison.json", value)
    print(
        json.dumps({"compatible": value["compatible"], "suites": value["suites"]}),
        flush=True,
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("evidence", type=Path)
    p.add_argument("--work", type=Path)
    p.add_argument("--linux-saves", action="store_true")
    a = p.parse_args()
    if a.work:
        play(a.work.resolve(), a.evidence.resolve(), a.linux_saves)
    elif measure(a.evidence.resolve()) != read(a.evidence / "comparison.json"):
        raise ValueError("The standard games differ from the original comparison")
