"""Rebuild the distributable source from the prior download and the tested reader."""
from argparse import ArgumentParser
from gzip import GzipFile
from io import BytesIO
from pathlib import Path
import tarfile

from capture import HERE, IDS, SOURCE, digest


def package(base, trial, output):
    if digest(base) != SOURCE or digest(trial/"flash_sequence.py") != IDS["trial"]["flash_sequence"]:
        raise ValueError("Unexpected release archive or reader implementation")
    new_test = "tests/test_reused_flash_pictures.py"
    additions = {"flash_sequence.py": (trial/"flash_sequence.py").read_bytes(),
                 new_test: (HERE/"test_reused_flash_pictures.py").read_bytes()}
    with tarfile.open(base) as prior:
        names = {member.name for member in prior if member.isfile()}
        assert new_test not in names and "flash_sequence.py" in names
        with output.open("wb") as raw, GzipFile(filename="", mode="wb", fileobj=raw, mtime=0) as compressed:
            with tarfile.open(fileobj=compressed, mode="w|", format=tarfile.GNU_FORMAT) as archive:
                for name in sorted(names | additions.keys()):
                    data = additions[name] if name in additions else prior.extractfile(name).read()
                    member = tarfile.TarInfo(name)
                    member.size, member.mode = len(data), 0o644
                    archive.addfile(member, BytesIO(data))


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    for name in ("base", "trial", "output"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    package(args.base, args.trial, args.output)
