"""Rebuild the frozen notebooks and play one registered maze pair on stock Ubuntu."""

from argparse import ArgumentParser
from hashlib import file_digest
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[2]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import stage
from pack_pair import pack_pair


def read(path):
    return json.loads(path.read_bytes())


def digest(path):
    with path.open("rb") as f:
        return file_digest(f, "sha256").hexdigest()


def build_stair_trial(root):
    released = root / "released"
    source = root / "trial/source"
    shutil.copytree(
        released / "source",
        source,
        ignore=shutil.ignore_patterns("__pycache__", "*.so"),
    )
    subprocess.run(
        ["patch", "-p1", "-i", HERE / "planner.patch"], cwd=source, check=True
    )
    for test in (
        HERE.parent / "test_deadline.py",
        HERE.parent / "two-flowers/test_flower_pair.py",
    ):
        assert not (source / "tests" / test.name).exists()
        shutil.copyfile(test, source / "tests" / test.name)
    (source.parent / "kit").symlink_to(released / "kit", target_is_directory=True)
    book = source.parent / "sdcp-contest.ipynb"
    subprocess.run(
        [sys.executable, "build_submission.py", book], cwd=source, check=True
    )


def build(root, study=HERE, *, control=HERE / "release.json"):
    released = root / "released"
    stage(released, notebook_release=read(control))
    ids = read(study / "builds.json")
    if study == HERE:
        build_stair_trial(root)
    else:
        stage(root / "trial", notebook_release=read(study / "download.json"))
    for role in ("release", "trial"):
        player = released if role == "release" else root / "trial"
        assert digest(player / "source/agent.py") == ids[role]["agent"]
        assert digest(player / "sdcp-contest.ipynb") == ids[role]["notebook"]
        (helpers,) = [
            c
            for c in read(player / "sdcp-contest.ipynb")["cells"]
            if c["id"] == "native-helpers"
        ]
        command = (
            "".join(helpers["source"])
            + "\nassert all(results.values()) and set(results) == "
            + repr(set(read(study / "package.json")["native_helpers"]))
        )
        subprocess.run(
            [sys.executable, "-c", command], cwd=player / "source", check=True
        )


def execute(root, board, study=HERE, schedule_file=HERE / "schedule.json", label="linux",
            *, control=HERE / "release.json"):
    schedule = read(schedule_file)
    setup = schedule["boards"][board]
    root.mkdir(parents=True)
    build(root, study, control=control)
    games = root / "games"
    games.mkdir()
    exits = {}
    date = setup.get("requested_date", setup["date"])
    reference = None
    for role in setup["order"]:
        capture = subprocess.run(
            [
                sys.executable,
                "-u",
                BENCH / "flight-closing/stock-clock/capture.py",
                root / role,
                games / (board + "-" + role),
                "--game",
                "blarglike",
                "--minutes",
                str(schedule["seconds"] / 60),
                *(["--practice-date", date] if date else []),
                *(["--reference-pictures", reference] if reference else []),
            ],
            check=False,
        )
        exits[role] = capture.returncode
        folder = games / (board + "-" + role)
        if capture.returncode and not all(
            (folder / name).is_file()
            for name in (
                "practice.json",
                "gga_run_details.json",
                "submission.parquet",
                "turns.jsonl",
                "last-pair.json",
            )
        ):
            capture.check_returncode()
        if reference is None:
            reference = folder / "decision-pictures"
    dest = root / "evidence"
    dest.mkdir()
    asset = pack_pair(games, board, dest / (label + "-" + board + ".tar.zst"))
    (dest / "archive.json").write_text(json.dumps(asset, indent=2) + "\n")
    (dest / "host.json").write_text(
        json.dumps(
            {
                "os": platform.system(),
                "machine": platform.machine(),
                "run": os.getenv("GITHUB_RUN_ID"),
                "order": setup["order"],
                "capture_exit_codes": exits,
                "stage": read(root / "released/stage.json"),
            },
            indent=2,
        )
        + "\n"
    )
    subprocess.run(
        [
            sys.executable,
            HERE / "audit_pair.py",
            root,
            games,
            board,
            dest / "scores.json",
            "--builds", study / "builds.json",
            "--schedule", schedule_file,
        ],
        check=True,
    )


if __name__ == "__main__":
    p = ArgumentParser(description=__doc__)
    p.add_argument("root", type=Path)
    p.add_argument("board")
    p.add_argument("--study", type=Path, default=HERE)
    p.add_argument("--schedule", type=Path, default=HERE / "schedule.json")
    p.add_argument("--label", default="linux")
    p.add_argument("--control", type=Path, default=HERE / "release.json")
    a = p.parse_args()
    execute(a.root.resolve(), a.board, a.study.resolve(), a.schedule.resolve(), a.label,
            control=a.control.resolve())
