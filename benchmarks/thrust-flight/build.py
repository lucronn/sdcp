"""Rebuild either measured notebook from the previous published practice source."""

import argparse
import gzip
import io
import json
import shutil
import subprocess
import sys
import tarfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROTOCOL = json.loads((HERE / "protocol.json").read_bytes())


def build(package, destination, role, archive_path=None):
    if (
        sha256(package.read_bytes()).hexdigest()
        != "036595535184f5dd3f7ea41456747a95e58e6774c402aaad1ba5642d63dd893c"
    ):
        raise ValueError("Unexpected practice-source download")
    destination.mkdir(parents=True)
    with tarfile.open(package) as archive:
        names = [m.name for m in archive if m.isfile()]
        archive.extractall(destination, filter="data")
    subprocess.run(
        ["patch", "-p1", "-i", HERE / "integration.patch"], cwd=destination, check=True
    )
    for name in ("thrust_flight.py", "tests/test_thrust_flight.py"):
        assert name not in names
        shutil.copyfile(HERE / role / Path(name).name, destination / name)
        names.append(name)
    notebook = destination / "sdcp-contest.ipynb"
    subprocess.run(
        [sys.executable, "build_submission.py", notebook], cwd=destination, check=True
    )
    if sha256(notebook.read_bytes()).hexdigest() != PROTOCOL[role]:
        raise ValueError("Rebuilt notebook differs from the played notebook")
    if archive_path:
        with (
            archive_path.open("wb") as raw,
            gzip.GzipFile(fileobj=raw, filename="", mode="wb", mtime=0) as gz,
            tarfile.open(fileobj=gz, mode="w") as archive,
        ):
            for name in sorted(names):
                contents = (destination / name).read_bytes()
                meta = tarfile.TarInfo(name)
                meta.size = len(contents)
                meta.mode = 0o644
                archive.addfile(meta, io.BytesIO(contents))
    return notebook


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("source", type=Path)
    cli.add_argument("destination", type=Path)
    cli.add_argument("role", choices=("trial", "lookahead"))
    cli.add_argument("--archive", type=Path)
    args = cli.parse_args()
    print(
        build(
            args.source.resolve(), args.destination.resolve(), args.role, args.archive
        )
    )
