"""Run a registered first game and retain its original camera and input records."""

import argparse
import json
import subprocess
import sys
from datetime import UTC, datetime
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
BOARDS = {"a": "2027-02-01", "b": "2027-02-03", "c": "2027-02-05"}
ORDER = ("release-a", "release-b", "trial-b", "trial-c", "release-c", "trial-a")


def play(project, kit, release, trial, destination, names):
    destination.mkdir(parents=True, exist_ok=True)
    evidence = destination / "evidence"
    evidence.mkdir(exist_ok=True)
    pins = json.loads((HERE / "frozen.json").read_bytes())
    assert sha256((HERE / "fixture.json").read_bytes()).hexdigest() == pins["fixture"]
    play_script = HERE.parent / "unfamiliar-paddle/play.py"
    pack = HERE.parent / "animated-number-merge/pack_game.py"
    for name in names:
        role, board = name.split("-")
        book = {"trial": trial, "release": release}[role]
        assert sha256(book.read_bytes()).hexdigest() == pins[role]
        raw = destination / name
        output = evidence / name
        if raw.exists() or output.exists():
            raise FileExistsError(name)
        started = datetime.now(UTC).isoformat()
        with (destination / (name + ".log")).open("x") as log:
            cmd = [
                sys.executable,
                play_script,
                project,
                kit,
                book,
                raw,
                "board-1",
                "--minutes",
                "1",
                "--day",
                BOARDS[board],
                "--seed-salt",
                "visible-clues-" + board,
            ]
            result = subprocess.run(
                cmd, stdout=log, stderr=subprocess.STDOUT, check=False
            )
        ended = datetime.now(UTC).isoformat()
        output.mkdir()
        entry = {
            "game": name,
            "notebook": pins[role],
            "started": started,
            "ended": ended,
            "exit_code": result.returncode,
        }
        (output / "launch.json").write_text(json.dumps(entry, indent=2) + "\n")
        result.check_returncode()
        subprocess.run(
            [sys.executable, pack, raw, output, output / "game.tar.gz", pins[role]],
            check=True,
        )
        print(name, ended, flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("project", "kit", "release", "trial", "destination"):
        cli.add_argument(arg, type=Path)
    cli.add_argument("names", nargs="*")
    args = cli.parse_args()
    allowed = {f"{role}-{b}" for role in ("release", "trial") for b in BOARDS}
    if any(name not in allowed for name in args.names):
        cli.error(f"expected a game from {sorted(allowed)}")
    play(
        args.project.resolve(),
        args.kit.resolve(),
        args.release.resolve(),
        args.trial.resolve(),
        args.destination.resolve(),
        args.names or ORDER,
    )
