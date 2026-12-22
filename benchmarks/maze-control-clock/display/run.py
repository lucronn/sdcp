"""Run the released notebook through the organizer with its two supported Chromium launch modes."""

import json
import os
import platform
import subprocess
import sys
from importlib.metadata import version
from pathlib import Path

from study import CONFIG, HERE, results

BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage
from linux import pack


def run(root):
    stage(root, notebook_release=CONFIG)
    raw = root / "receipts"
    raw.mkdir()
    (raw / "machine.json").write_text(
        json.dumps(
            {
                "architecture": platform.machine(),
                "os": platform.freedesktop_os_release()["PRETTY_NAME"],
                "kernel": platform.release(),
                "cpus": sorted(os.sched_getaffinity(0)),
                "python": platform.python_version(),
                "playwright": version("playwright"),
                "github_run": os.environ.get("GITHUB_RUN_ID"),
                "staging": json.loads((root / "stage.json").read_bytes()),
            },
            indent=2,
        )
        + "\n"
    )

    def game(name, minutes):
        command = [
            sys.executable,
            HERE.parent / "play.py",
            root / "source",
            root / "kit",
            root / "sdcp-contest.ipynb",
            raw / name,
            raw / "pictures",
            CONFIG["salt"],
            "--minutes",
            str(minutes),
        ]
        env = os.environ.copy()
        env.pop("DISPLAY", None)
        if name.startswith("xvfb"):
            command = ["xvfb-run", "-a", *command, "--headed"]
        print("Starting", name, flush=True)
        with (raw / (name + ".log")).open("w") as log:
            process = subprocess.run(
                command, env=env, stdout=log, stderr=subprocess.STDOUT
            )
        if process.returncode:
            print((raw / (name + ".log")).read_text()[-2400:], flush=True)
        return process.returncode

    failures = [name for name in CONFIG["order"] if game(name, CONFIG["seconds"] / 60)]
    score = results(raw, root / "source")
    if score["full_trigger"]:
        if game("xvfb-full", 10):
            failures.append("xvfb-full")
        score = results(raw, root / "source")
    (raw / "results.json").write_text(json.dumps(score, indent=2) + "\n")
    print(
        {
            name: (v["episode_wall_s"], v["decisions"], v["renderer"])
            for name, v in score["games"].items()
        },
        flush=True,
    )
    if failures:
        raise RuntimeError(f"Game processes failed: {failures}")


if __name__ == "__main__":
    root = Path(sys.argv[1]).resolve()
    if sys.argv[2:] == ["--pack"]:
        pack(root, [*CONFIG["order"], "xvfb-full"])
    else:
        run(root)
