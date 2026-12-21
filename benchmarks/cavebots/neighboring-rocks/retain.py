"""Preserve the ordinary organizer output and the pictures used in each decision."""

import argparse
import gzip
import json
import shutil
import sys
from pathlib import Path

from survey import BENCH, run_survey

sys.path.insert(0, str(BENCH / "animated-number-merge"))
from pack_game import pack


def retain(run, study, archive, base=None):
    result = run_survey(run)
    study.mkdir(parents=True, exist_ok=True)
    for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / name, study / name)
    for name in ("turns.jsonl", "pictures.json"):
        (study / (name + ".gz")).write_bytes(
            gzip.compress((run / name).read_bytes(), mtime=0)
        )
    if not archive.exists():
        base_hash = None
        if base is not None:
            origin = json.loads((study.parent / "september/gateway.json").read_bytes())
            base_hash = origin["archive_sha256"]
        pack(run, study, archive, result["notebook"], base, base_hash)
    (study / "survey.json").write_text(json.dumps(result, indent=2) + "\n")
    print(
        result["day"],
        result["replies"],
        result["clean"],
        result["interior"],
        flush=True,
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for key in ("run", "study", "archive"):
        cli.add_argument(key, type=Path)
    cli.add_argument(
        "--base",
        type=Path,
        help="Share identical JPEGs with the verified September archive",
    )
    retain(**vars(cli.parse_args()))
