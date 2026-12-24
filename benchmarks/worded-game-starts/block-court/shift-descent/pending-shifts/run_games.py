"""Run the preregistered second study after the first four games have finished."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
ORDER = ("a-revised", "c-revised", "d-release", "d-revised")
SALTS = {
    "a": "paired-shift-descent-a",
    "c": "paired-shift-descent-c",
    "d": "count-unseen-shifts-d",
}
SIZES = {"a": [1024, 768], "c": [960, 760], "d": [864, 704]}


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("project", "kit_a", "kit_c", "kit_d", "release", "revised", "output"):
        cli.add_argument(name, type=lambda value: Path(value).resolve())
    args = cli.parse_args()
    ids = json.loads((HERE / "notebooks.json").read_bytes())
    for role in ("release", "revised"):
        with getattr(args, role).open("rb") as stream:
            assert file_digest(stream, "sha256").hexdigest() == ids[role]
    args.output.mkdir(exist_ok=True)
    for label in ORDER:
        b, role = label.split("-")
        kit = getattr(args, "kit_" + b)
        assert (
            json.loads((kit / "games.json").read_bytes())["default_viewport"]
            == SIZES[b]
        )
        target = args.output / label
        command = [
            sys.executable,
            str(HERE.parents[3] / "unfamiliar-paddle/play.py"),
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
            SALTS[b],
        ]
        with target.with_suffix(".log").open("x") as log:
            subprocess.run(command, stdout=log, stderr=subprocess.STDOUT, check=True)
