"""Verify the permanent release files and restore the organizer records for outcomes.py."""

import errno
import json
import shutil
import tarfile
from argparse import ArgumentParser
from hashlib import file_digest
from pathlib import Path

HERE = Path(__file__).resolve().parent


def restore(assets, records, *, study=HERE):
    files = json.loads((study / "archives.json").read_bytes())
    for name, pin in files.items():
        source = assets / name
        with source.open("rb") as data:
            if (
                source.stat().st_size != pin["bytes"]
                or file_digest(data, "sha256").hexdigest() != pin["sha256"]
            ):
                raise ValueError(f"Release file differs: {name}")
    records.mkdir(parents=True, exist_ok=False)
    for case in json.loads((study / "study.json").read_bytes())["days"]:
        folder = records / case
        prefix = "ubuntu-" + case + "-"
        with tarfile.open(assets / (prefix + "practice-records.tar.gz")) as archive:
            archive.extractall(folder, filter="data")
        for role in ("parent", "trial"):
            camera = assets / (prefix + role + "-decisions.zst")
            dest = folder / role / "decisions.zst"
            try:
                dest.hardlink_to(camera)
            except OSError as exc:
                if exc.errno not in (errno.EXDEV, errno.EPERM, errno.ENOTSUP):
                    raise
                shutil.copyfile(camera, dest)


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("assets", type=Path)
    cli.add_argument("records", type=Path)
    cli.add_argument("--study", type=Path, default=HERE, help="Directory containing study.json and archives.json")
    args = cli.parse_args()
    restore(args.assets.resolve(), args.records.resolve(), study=args.study.resolve())
