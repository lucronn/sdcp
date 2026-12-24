"""Run the registered practice games without changing the organizer or its clock."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ORDER = ("a-release", "a-candidate", "c-candidate", "c-release")


def main(args):
    ids = json.loads((HERE / "notebooks.json").read_bytes())
    for role in ("release", "candidate"):
        with getattr(args, role).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == ids[role]
    args.output.mkdir(parents=True, exist_ok=True)
    for label in ORDER:
        board, role = label.split("-")
        target = args.output / label
        kit = getattr(args, "kit_" + board)
        viewport = {"a": [1024, 768], "c": [960, 760]}[board]
        assert (
            json.loads((kit / "games.json").read_bytes())["default_viewport"]
            == viewport
        )
        if target.exists():
            # A partial first attempt stays available for inspection.
            practice = json.loads((target / "practice.json").read_bytes())
            assert practice["notebook_sha256"] == ids[role]
            assert practice["practice_seed_salt"] == "paired-shift-descent-" + board
            assert (
                practice["practice_date"] == "2026-12-24" and practice["minutes"] == 1
            )
            assert (target / "pictures.json").is_file()
            continue
        cmd = [
            sys.executable,
            str(HERE.parents[2] / "unfamiliar-paddle/play.py"),
            str(args.project),
            str(kit),
            str(getattr(args, role)),
            str(target),
            "blocks",
            "--minutes",
            "1",
            "--day",
            "2026-12-24",
            "--seed-salt",
            "paired-shift-descent-" + board,
        ]
        with target.with_suffix(".log").open("x") as log:
            subprocess.run(cmd, check=True, stdout=log, stderr=subprocess.STDOUT)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for item in ("project", "kit_a", "kit_c", "release", "candidate", "output"):
        cli.add_argument(item, type=lambda value: Path(value).resolve())
    main(cli.parse_args())
