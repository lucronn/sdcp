"""Check the frozen variant against the downloaded source, both saves and four stock games."""

from argparse import ArgumentParser
import json
import os
from pathlib import Path
import runpy
import subprocess
import sys

from play import HERE, BENCH, settings


def qualify(root, study=HERE):
    pins, _, _, test_file, counts = settings(study)
    prepare = runpy.run_path(str(BENCH / "racing-health/steering-timeline/run.py"))[
        "prepare"
    ]
    pair = root / "pair"
    url = f"https://github.com/lucronn/sdcp/releases/download/{pins['release']}/"
    study_config = {} if study == HERE else json.loads((study / "practice.json").read_bytes())
    prepare(
        pair,
        source_url=url + "practice-source.tar.gz",
        source_sha=pins["source"],
        book_url=url + "sdcp-contest.ipynb",
        study_dir=study,
        patch_file=study_config.get("patch_file", "reader.patch"),
        test_file=test_file,
        test_name=test_file,
        test_counts=counts,
        prerequisite_patches=study_config.get("prerequisite_patches", ()),
    )
    subprocess.run(["sudo", "mkdir", "-p", "/kaggle"], check=True)
    subprocess.run(["sudo", "chown", str(os.getuid()), "/kaggle"], check=True)
    subprocess.run(
        ["sudo", "install", "-m", "0444", pair / "trial.ipynb", "/entry.ipynb"],
        check=True,
    )
    builds = json.loads((study / "builds.json").read_bytes())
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
    report = check(root, study, counts)
    (root / "comparison.json").write_text(json.dumps(report, indent=2) + "\n")
    if not report["passed"]:
        raise ValueError("Stock compatibility requirements were missed")


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--study", type=Path, default=HERE)
    args = cli.parse_args()
    qualify(args.root.resolve(), args.study.resolve())
