"""Run the predeclared order through the original practice organizer."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
CASES = {
    "known": ("A", "2026-12-22", "tetris-preview-first", 60),
    "fresh-a": ("A", "2026-12-24", "sdcp-horizontal-credit-a", 90),
    "fresh-b": ("C", "2026-12-25", "sdcp-horizontal-credit-b", 90),
}
ROLES = ("single", "single-timed", "preview", "preview-timed")
ORDER = [
    ("known", "single-timed"),
    ("known", "preview-timed"),
    *(("fresh-a", role) for role in ROLES),
    *(("fresh-b", role) for role in reversed(ROLES)),
]


def run(args):
    identities = json.loads((HERE / "notebooks.json").read_bytes())
    cameras = json.loads((HERE.parent / "cameras.json").read_bytes())
    books = dict(zip(ROLES, args.notebooks, strict=True))
    for role, book in books.items():
        with book.open("rb") as f:
            assert file_digest(f, "sha256").hexdigest() == identities[role]
    args.output.mkdir(exist_ok=False)
    for board, role in ORDER:
        camera, day, salt, seconds = CASES[board]
        kit = {"A": args.kit_a, "C": args.kit_c}[camera]
        assert json.loads((kit / "games.json").read_bytes())["default_viewport"] == cameras[camera]["viewport"]
        target = args.output / f"{board}-{role}"
        command = [
            sys.executable, str(HERE.parents[2] / "unfamiliar-paddle/play.py"),
            str(args.project), str(kit), str(books[role]), str(target), "blocks",
            "--minutes", str(seconds / 60), "--day", day, "--seed-salt", salt,
        ]
        with target.with_suffix(".log").open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
        row = json.loads((target / "practice.json").read_bytes())
        assert row["notebook_sha256"] == identities[role]
        print(board, role, row["game_s"], row["steps"], row["agent_errors"], flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit_a", "kit_c", "output"):
        cli.add_argument(name, type=Path)
    cli.add_argument("notebooks", nargs=4, type=Path, help="Notebooks in ROLES order")
    run(cli.parse_args())
