"""Check the frozen variant against the downloaded source, both saves and four stock games."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

from play import HERE, BENCH, PINS


def qualify(root):
    prepare = runpy.run_path(str(BENCH / "racing-health/steering-timeline/run.py"))[
        "prepare"
    ]
    pair = root / "pair"
    url = f"https://github.com/lucronn/sdcp/releases/download/{PINS['release']}/"
    prepare(
        pair,
        source_url=url + "practice-source.tar.gz",
        source_sha=PINS["source"],
        book_url=url + "sdcp-contest.ipynb",
        study_dir=HERE,
        patch_file="reader.patch",
        test_file="test_responsive_minefield.py",
        test_name="test_responsive_minefield.py",
        test_counts=(600, 605),
    )
    subprocess.run(["sudo", "mkdir", "-p", "/kaggle"], check=True)
    subprocess.run(["sudo", "chown", str(os.getuid()), "/kaggle"], check=True)
    subprocess.run(
        ["sudo", "install", "-m", "0444", pair / "trial.ipynb", "/entry.ipynb"],
        check=True,
    )
    builds = json.loads((HERE / "builds.json").read_bytes())
    runner = BENCH / "four-color-memory/sequences/save_layouts.py"
    subprocess.run(
        [
            sys.executable,
            runner,
            pair,
            root / "saves",
            "--notebook-sha256",
            builds["trial"]["notebook"],
        ],
        check=True,
    )
    for role in ("release", "trial"):
        subprocess.run(
            [
                sys.executable,
                "practice_notebook.py",
                pair / (role + ".ipynb"),
                root / "stock" / role,
                "--official",
                pair / "kit",
                "--games",
                "all",
                "--minutes",
                ".5",
                "--practice-date",
                "2026-07-23",
                "--reuse-tool-catalog",
                "--hash-frames",
            ],
            cwd=pair / role,
            env={**os.environ, "PYTHONPATH": str(pair / "kit")},
            check=True,
        )
    check = runpy.run_path(str(BENCH / "three-in-a-row/check_compatibility.py"))[
        "check"
    ]
    report = check(root, HERE, (600, 605))
    (root / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        raise ValueError("Stock compatibility requirements were missed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    qualify(cli.parse_args().root.resolve())
