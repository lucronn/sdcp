"""Play the four preregistered comparisons and pack every original camera packet."""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BENCH = HERE.parents[1]
DATES = {"d": "2027-02-07", "e": "2027-02-09"}
ORDER = ("incumbent-d", "trial-d", "trial-e", "incumbent-e")


def run(project, kit, work, captures):
    pins = json.loads((HERE / "frozen.json").read_bytes())
    books = {"incumbent": HERE.parent / "trial.ipynb", "trial": HERE / "trial.ipynb"}
    for role, book in books.items():
        assert sha256(book.read_bytes()).hexdigest() == pins[role]
    work.mkdir(parents=True, exist_ok=True)
    captures.mkdir(parents=True, exist_ok=True)
    for name in ORDER:
        role, board = name.split("-")
        dest = work / name
        output = captures / name
        if dest.exists() or output.exists():
            raise FileExistsError(name)
        started = datetime.now(UTC).isoformat()
        with (work / (name + ".log")).open("x") as log:
            result = subprocess.run(
                [
                    sys.executable,
                    BENCH / "unfamiliar-paddle/play.py",
                    project,
                    kit,
                    books[role],
                    dest,
                    "board-1",
                    "--minutes",
                    "1",
                    "--day",
                    DATES[board],
                    "--seed-salt",
                    "visible-help-" + board,
                ],
                stdout=log,
                stderr=subprocess.STDOUT,
                check=False,
            )
        output.mkdir()
        launch = {
            "notebook": pins[role],
            "started": started,
            "ended": datetime.now(UTC).isoformat(),
            "exit_code": result.returncode,
            "game": name,
        }
        (output / "launch.json").write_text(json.dumps(launch, indent=2) + "\n")
        result.check_returncode()
        subprocess.run(
            [
                sys.executable,
                BENCH / "animated-number-merge/pack_game.py",
                dest,
                output,
                output / "game.tar.gz",
                pins[role],
            ],
            check=True,
        )
        print(name, launch["ended"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "kit", "work"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("--captures", type=Path)
    args = cli.parse_args()
    run(
        args.project.resolve(),
        args.kit.resolve(),
        args.work.resolve(),
        (args.captures or args.work / "captures").resolve(),
    )
