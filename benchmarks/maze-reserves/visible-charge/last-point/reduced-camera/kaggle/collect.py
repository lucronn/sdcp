"""Verify the private version and export only its six public-source native readers."""

from argparse import ArgumentParser
import gzip
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
import tarfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "kaggle"))
from practice import verify_save

ASSET = "kaggle-v1-native-readers.tar.gz"


def identity(data):
    return {"bytes": len(data), "sha256": sha256(data).hexdigest()}


def verify_elf(data, name):
    if (len(data) < 64 or data[:7] != b"\x7fELF\x02\x01\x01"
            or struct.unpack_from("<HH", data, 16) != (3, 62)):
        raise ValueError(f"Expected a little-endian Linux x86-64 shared library: {name}")


def collect(package_dir, fetched, dest, *, package_file=HERE.parent / "package.json",
            release_file=HERE.parent / "candidate.json"):
    package, hosted = verify_save(package_dir, fetched, package_file=package_file)
    if hosted["version"] != 1:
        raise ValueError("This release receipt requires private version 1")
    helpers = fetched / "helpers"
    names = sorted(package["native_helpers"])
    if sorted(p.name for p in helpers.iterdir()) != names:
        raise ValueError("Downloaded helper names differ from the release")
    payloads = {}
    for name in names:
        data = (helpers / name).read_bytes()
        verify_elf(data, name)
        payloads[name] = data

    dest.mkdir(parents=True, exist_ok=True)
    asset = dest / ASSET
    out = BytesIO()
    with gzip.GzipFile(filename="", mode="wb", fileobj=out, mtime=0) as compressed:
        with tarfile.open(fileobj=compressed, mode="w") as archive:
            for name, data in payloads.items():
                entry = tarfile.TarInfo(name)
                entry.size = len(data)
                archive.addfile(entry, BytesIO(data))
    blob = out.getvalue()
    asset.write_bytes(blob)
    receipt = {"returned_notebook": hosted["returned_sha256"], "version": hosted["version"],
               "release": json.loads(release_file.read_bytes())["release"],
               "helpers": {name: identity(data) for name, data in payloads.items()}, "asset": {ASSET: identity(blob)}}
    (dest / "readers.json").write_text(json.dumps(receipt, indent=2) + "\n")
    return receipt


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    for name in ("package", "fetched", "destination"):
        parser.add_argument(name, type=Path)
    parser.add_argument("--package-file", type=Path, default=HERE.parent / "package.json")
    parser.add_argument("--release-file", type=Path, default=HERE.parent / "candidate.json")
    args = parser.parse_args()
    print(json.dumps(collect(args.package, args.fetched, args.destination,
                             package_file=args.package_file, release_file=args.release_file), indent=2))
