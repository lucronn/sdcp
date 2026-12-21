"""Prepare one anonymous race using the unmodified public game and gateway."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"


def prepare(source, target, case):
    with source.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ARCHIVE
    config = json.loads(Path(__file__).with_name("cases.json").read_bytes())[case]
    with ZipFile(source) as archive:
        target.mkdir(parents=True, exist_ok=False)
        for member in archive.infolist():
            name = member.filename
            if name.startswith(("assets/Racing/", "gga/", "kaggle_evaluation/")) or name in (
                "assets.sha256", "dataset_provenance.json"
            ):
                archive.extract(member, target)
        registry = json.loads(archive.read("games.json"))
    row = registry["games"]["off_line"]
    row.update({key: config[key] for key in ("description", "controls", "viewport")})
    row.update(published=False, title="Practice game", genre="Practice")
    (target / "games.json").write_text(json.dumps(registry, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("case", choices=["A", "B"])
    args = parser.parse_args()
    prepare(args.source, args.target, args.case)
