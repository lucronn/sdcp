"""Stage the public flight unchanged, with its display name withheld by the organizer."""

import argparse
from hashlib import file_digest
import json
from pathlib import Path
from zipfile import ZipFile

ARCHIVE = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"
CASES = json.loads(Path(__file__).with_name("cases.json").read_bytes())


def prepare(source, target, case):
    with source.open("rb") as stream:
        assert file_digest(stream, "sha256").hexdigest() == ARCHIVE
    target.mkdir(parents=True)
    with ZipFile(source) as archive:
        for name in archive.namelist():
            if name.startswith(("assets/Action/", "gga/", "kaggle_evaluation/")) or name in (
                "assets.sha256", "dataset_provenance.json",
            ):
                archive.extract(name, target)
        registry = json.loads(archive.read("games.json"))
    withhold(target, registry, case)


def withhold(target, registry, case):
    row = registry["games"]["asteroid_capitalist"]
    row.update(CASES[case], published=False)
    (target / "games.json").write_text(json.dumps(registry, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    prepare(args.source, args.target, args.case)
