"""Retain a two-minute candidate run and only the JPEGs absent from its matched control."""

import argparse
import gzip
import json
import shutil
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from compact import pack as pack_crops, read
from dig_history import compare
from survey import BENCH, run_survey

sys.path.insert(0, str(BENCH / "animated-number-merge"))
from pack_game import pack as pack_archive


def retain(run, project, month, base, archive):
    study = HERE / month
    control = read(HERE.parent / month / "gateway.json")
    survey = run_survey(run)
    assert survey["day"] == control["date"]
    assert survey["notebook"] == read(HERE / "identity.json")["notebook"]
    history = compare(run, project, updated=True)
    for name, record in (("history", history), ("survey", survey)):
        (study / (name + ".json")).write_text(json.dumps(record, indent=2) + "\n")
    for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
        shutil.copyfile(run / name, study / name)
    for name in ("turns.jsonl", "pictures.json"):
        (study / (name + ".gz")).write_bytes(
            gzip.compress((run / name).read_bytes(), mtime=0)
        )
    pack_crops(run, study)
    rows = [
        json.loads(line) for line in (run / "turns.jsonl").read_bytes().splitlines()
    ]
    for row in rows:
        if "cave_build_offer" in row or "cave_build_spend" in row:
            shutil.copyfile(
                run / "pictures" / (row["image_sha256"] + ".jpg"),
                study / f"building-{row['frame']}.jpg",
            )
    pack_archive(
        run, study, archive, survey["notebook"], base, control["archive_sha256"]
    )


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("run", type=Path)
    cli.add_argument("project", type=lambda s: Path(s).resolve())
    cli.add_argument("month", choices=("september", "may"))
    cli.add_argument("base", type=Path)
    cli.add_argument("archive", type=Path)
    retain(**vars(cli.parse_args()))
