"""Store the original game files in a standard tar.zst, in order of first observation."""

import argparse
from hashlib import file_digest, sha256
import json
import os
from pathlib import Path, PurePosixPath
import re
import shutil
import subprocess
import tarfile
from tempfile import TemporaryDirectory


def checksum(path):
    with path.open("rb") as stream:
        return file_digest(stream, "sha256").hexdigest()


def read_files(bundle, destination=None):
    """Read and hash each regular member. Optionally spool its bytes for reordering."""
    files = {}
    for member in bundle:
        path = PurePosixPath(member.name)
        if path.is_absolute() or ".." in path.parts:
            raise ValueError(f"Unexpected path {member.name}")
        if member.isdir():
            continue
        if (
            not member.isfile()
            or path.as_posix() != member.name
            or member.name in files
        ):
            raise ValueError(f"Unexpected archive member {member.name}")
        with bundle.extractfile(member) as body:
            if destination is None:
                digest = file_digest(body, "sha256").hexdigest()
            else:
                target = destination / member.name
                target.parent.mkdir(parents=True, exist_ok=True)
                with target.open("xb") as out:
                    shutil.copyfileobj(body, out)
                if target.stat().st_size != member.size:
                    raise ValueError(f"Truncated member {member.name}")
                digest = checksum(target)
        files[member.name] = (member.size, digest)
    return files


def recording_order(folder, files):
    indices = [n for n in files if PurePosixPath(n).name == "pictures.json"]
    if len(indices) != 1:
        raise ValueError("Expected one gateway picture index")
    index = PurePosixPath(indices[0])
    prefix = (index.parent / "pictures").as_posix() + "/"
    packets = json.loads((folder / index).read_bytes())
    order = {}
    samples = 0
    for packet in packets:
        for _, key in [*packet["recent"], (packet["seconds"], packet["image"])]:
            samples += 1
            if not re.fullmatch(r"[0-9a-f]{64}", key):
                raise ValueError("Malformed picture reference")
            name = prefix + key + ".jpg"
            if name not in files or files[name][1] != key:
                raise ValueError(f"Picture bytes missing or different: {name}")
            order.setdefault(name, None)
    stored = {n for n in files if n.startswith(prefix)}
    if not order or stored != order.keys():
        raise ValueError("Stored pictures differ from the gateway index")
    return [*sorted(files.keys() - stored), *order], len(order), samples


def encode(folder, files, names, destination):
    with (
        destination.open("xb") as target,
        subprocess.Popen(
            ["zstd", "-q", "-3", "--long=23", "-T1", "-c"],
            stdin=subprocess.PIPE,
            stdout=target,
        ) as proc,
    ):
        try:
            with tarfile.open(fileobj=proc.stdin, mode="w|") as bundle:
                for name in names:
                    member = tarfile.TarInfo(name)
                    member.size = files[name][0]
                    with (folder / name).open("rb") as src:
                        bundle.addfile(member, src)
        finally:
            proc.stdin.close()
        if proc.wait() != 0:
            raise RuntimeError("Zstandard could not write the recording")


def verify_compressed(path, original):
    with subprocess.Popen(
        ["zstd", "-q", "-dc", str(path)], stdout=subprocess.PIPE
    ) as proc:
        with tarfile.open(fileobj=proc.stdout, mode="r|") as bundle:
            copied = read_files(bundle)
        while proc.stdout.read(1024 * 1024):
            pass
        if proc.wait() != 0 or copied != original:
            raise ValueError("Decompressed files differ from the original recording")


def pack(source, destination):
    with TemporaryDirectory(dir=destination.parent) as temp:
        staging = Path(temp)
        with tarfile.open(source, "r|gz") as bundle:
            files = read_files(bundle, staging / "original")
        names, pictures, samples = recording_order(staging / "original", files)
        packed = staging / "checked.tar.zst"
        encode(staging / "original", files, names, packed)
        verify_compressed(packed, files)
        original_bytes, compressed_bytes = source.stat().st_size, packed.stat().st_size
        result = dict(
            original_sha256=checksum(source),
            archive_sha256=checksum(packed),
            original_bytes=original_bytes,
            archive_bytes=compressed_bytes,
            saved_bytes=original_bytes - compressed_bytes,
            ratio=compressed_bytes / original_bytes,
            verified_files=len(files),
            verified_pictures=pictures,
            picture_references=samples,
            uncompressed_file_bytes=sum(n for n, _ in files.values()),
            file_manifest_sha256=sha256(
                json.dumps(files, sort_keys=True, separators=(",", ":")).encode()
            ).hexdigest(),
            passed_size_cutoff=compressed_bytes * 5 <= original_bytes * 3,
        )
        os.link(packed, destination)
        return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("original", "archive", "report"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    report = pack(args.original, args.archive)
    args.report.write_text(json.dumps(report, indent=2) + "\n")
    print(json.dumps(report), flush=True)
