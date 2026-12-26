"""Build both registered notebooks and play one native pair from the same original game."""

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PUZZLE = HERE.parent
BENCH = PUZZLE.parent
sys.path.insert(0, str(PUZZLE / "contest"))
from play_pair import REVISION, fetch, has_full_clock, read, stage, stage_puzzle

sys.path.insert(0, str(BENCH / "racing-health/visible-lookahead"))
from pair import check_player


def save(path, value):
    path.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n")


def prepare(players, study=HERE, test="test_landing_group.py"):
    stage(
        players, notebook_release=read(study / "release.json"), keep_source_archive=True
    )
    (players / "release").symlink_to(players / "source", target_is_directory=True)
    (players / "release.ipynb").symlink_to(players / "sdcp-contest.ipynb")
    portable = players / "portable"
    subprocess.run(
        [
            sys.executable,
            BENCH / "racing-health/racing-side-clearance/release_package.py",
            players / "practice-source.tar.gz",
            players / "kit",
            portable,
            "--study",
            study,
            "--tests",
            test,
        ],
        check=True,
    )
    assert read(portable / "package.json") == read(study / "package.json")
    (players / "trial").symlink_to(portable / "installed", target_is_directory=True)
    (players / "trial.ipynb").symlink_to(portable / "sdcp-contest.ipynb")
    for role, pin in read(study / "builds.json").items():
        check_player(players, role, pin)
        assert (
            sha256((players / role / "hexagon.py").read_bytes()).hexdigest()
            == pin["hexagon"]
        )


def run(root, name, study=HERE, test="test_landing_group.py", first_only=False):
    course = read(study / "courses.json")[name]
    root.mkdir(parents=True)
    players = root / "players"
    prepare(players, study, test)
    game = root / "game.tar.gz"
    game.write_bytes(
        fetch("https://codeload.github.com/Hextris/hextris/tar.gz/" + REVISION)
    )
    kit = root / "puzzle-kit"
    stage_puzzle(game, players / "kit", kit)
    evidence = root / "evidence"
    evidence.mkdir()
    save(
        evidence / "host.json",
        dict(
            run=os.environ.get("GITHUB_RUN_ID"),
            system=platform.system(),
            arch=platform.machine(),
            course=name,
            stage=read(players / "stage.json"),
            builds=read(study / "builds.json"),
            package=read(players / "portable/package.json"),
        ),
    )
    for attempt in (("first",) if first_only else ("first", "repeat")):
        dest = evidence / attempt
        dest.mkdir()
        for role in course["order"]:
            subprocess.run(
                [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    players / role,
                    kit,
                    players / (role + ".ipynb"),
                    dest / role,
                    course["game"],
                    "--minutes",
                    str(course["seconds"] / 60),
                    "--day",
                    course["day"],
                    "--seed-salt",
                    course["salt"],
                ],
                check=True,
            )
        if all(
            has_full_clock(dest / role, course["seconds"]) for role in course["order"]
        ):
            break


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("course")
    cli.add_argument("--study", type=Path, default=HERE)
    cli.add_argument("--test", default="test_landing_group.py")
    cli.add_argument("--first-only", action="store_true")
    a = cli.parse_args()
    run(a.root.resolve(), a.course, a.study.resolve(), a.test, a.first_only)
