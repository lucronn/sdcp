"""Play the frozen notebooks at a fresh viewport in the original public organizer."""

from argparse import ArgumentParser
from io import BytesIO
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
sys.path.insert(0, str(BENCH / "submission-output/public-roster/hosted-linux"))
from prepare import fetch, stage, verified

sys.path.insert(0, str(HERE.parent))
from stage import stage as stage_game


def read(p):
    return json.loads(p.read_bytes())


def hosted(root, name, timing_study=None):
    study = HERE / timing_study if timing_study else HERE
    timing = timing_study is not None
    (test_file,) = study.glob("test_*.py")
    configs = read(HERE / "courses.json")
    root.mkdir(parents=True)
    parent = root / "parent"
    stage(parent, notebook_release=read(study / "release.json"), keep_source_archive=True)
    portable = root / "portable"
    subprocess.run(
        [
            sys.executable,
            BENCH / "racing-health/racing-side-clearance/release_package.py",
            parent / "practice-source.tar.gz",
            parent / "kit",
            portable,
            "--study",
            study,
            "--tests",
            test_file.name,
        ],
        check=True,
    )
    assert read(portable / "package.json") == read(study / "package.json")
    players = {"trial": (portable / "installed", portable / "sdcp-contest.ipynb")}
    if not timing:
        remote = "https://github.com/lucronn/sdcp/releases/download/reversi-visible-board-study/"
        reference = read(HERE.parent / "window/package.json")
        data = verified(
            fetch(remote + "toolbar-source.tar.gz"), reference["source"], "toolbar source"
        )
        with tarfile.open(fileobj=BytesIO(data)) as archive:
            archive.extractall(root / "toolbar", filter="data")
        toolbar = root / "toolbar.ipynb"
        toolbar.write_bytes(
            verified(
                fetch(remote + "toolbar-trial.ipynb"), reference["notebook"], "toolbar notebook"
            )
        )
        players["toolbar"] = (root / "toolbar", toolbar)
    game = root / "game"
    stage_game(
        parent / "kit", root / "game.tar.gz", game, configs["upstream"], configs[name]["size"]
    )
    evidence = root / "evidence"
    evidence.mkdir()
    (evidence / "host.json").write_text(
        json.dumps(
            dict(
                run=os.environ["GITHUB_RUN_ID"],
                size=configs[name]["size"],
                course=name,
                stage=read(parent / "stage.json"),
                builds=read(study / "builds.json"),
            ),
            indent=2,
        )
        + "\n"
    )
    order = ("toolbar", "trial") if name == "row" else ("trial", "toolbar")
    for role in ("trial",) if timing else order:
        source, book = players[role]
        for attempt in (role, role + "-repeat"):
            dest = evidence / attempt
            subprocess.run(
                [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    source,
                    game,
                    book,
                    dest,
                    "placement",
                    "--minutes",
                    "1",
                    "--day",
                    configs["day"],
                    "--seed-salt",
                    configs["salt"],
                ],
                check=True,
            )
            row = read(dest / "practice.json")
            assert row["notebook_sha256"] == read(study / "builds.json")[role]["notebook"]
            if (
                not timing
                and row["steps"] == 299
                and not (row["agent_errors"] or row["dropped"] or row["refused"])
            ):
                break


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("name", choices=["row", "column"])
    cli.add_argument("--timing", action="store_true")
    cli.add_argument("--timing-study", choices=("fast", "dispatch"))
    args = cli.parse_args()
    hosted(args.root.resolve(), args.name, args.timing_study or ("fast" if args.timing else None))
