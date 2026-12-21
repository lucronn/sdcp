"""Play the four registered fresh games sequentially and preserve each organizer receipt."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
BENCHMARKS = HERE.parents[2]
CASES = {
    "first": ("2026-12-22", "tetris-preview-first", [1024, 768]),
    "second": ("2026-12-23", "tetris-preview-second", [960, 760]),
}
ORDER = (
    ("first", "parent"),
    ("first", "trial"),
    ("second", "trial"),
    ("second", "parent"),
)


def play(args):
    ids = json.loads((HERE / "identity.json").read_bytes())
    books = {"parent": args.parent, "trial": args.trial}
    for role, path in books.items():
        with path.open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == ids[role]
    args.output.mkdir(exist_ok=False)
    for board, role in ORDER:
        day, salt, viewport = CASES[board]
        kit = args.first_kit if board == "first" else args.second_kit
        assert (
            json.loads((kit / "games.json").read_bytes())["default_viewport"]
            == viewport
        )
        target = args.output / f"{board}-{role}"
        command = [
            sys.executable,
            str(BENCHMARKS / "unfamiliar-paddle/play.py"),
            str(args.project),
            str(kit),
            str(books[role]),
            str(target),
            "blocks",
            "--minutes",
            "1",
            "--day",
            day,
            "--seed-salt",
            salt,
        ]
        with target.with_suffix(".log").open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        row = json.loads((target / "practice.json").read_bytes())
        assert row["notebook_sha256"] == ids[role]
        print(board, role, row["game_s"], row["steps"], row["agent_errors"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "first_kit", "second_kit", "parent", "trial", "output"):
        parser.add_argument(name, type=Path)
    play(parser.parse_args())
