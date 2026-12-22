"""Stage the official Cavebots game with its name withheld and its control description rewritten."""
import argparse
import json
from hashlib import file_digest
from pathlib import Path
from zipfile import ZipFile

ARCHIVE_SHA256 = "4389ccac9f11cadcd38c4a4cfd1fd742e86c602c0cd0381c607087a9e32301bb"
CASES = json.loads(Path(__file__).with_name("cases.json").read_bytes())


def prepare(archive, target, case):
    with archive.open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != ARCHIVE_SHA256:
            raise ValueError("Unexpected public practice archive")
    target.mkdir(parents=True)
    with ZipFile(archive) as kit:
        for name in kit.namelist():
            if name.startswith(("assets/Strategy/cavebots/", "gga/", "kaggle_evaluation/")) or name in (
                "assets.sha256", "dataset_provenance.json",
            ):
                kit.extract(name, target)
        catalog = json.loads(kit.read("games.json"))
    catalog["games"]["cavebots"].update(CASES[case], published=False)
    (target / "games.json").write_text(json.dumps(catalog, indent=2) + "\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archive", type=Path)
    parser.add_argument("target", type=Path)
    parser.add_argument("case", choices=CASES)
    args = parser.parse_args()
    prepare(args.archive, args.target, args.case)
