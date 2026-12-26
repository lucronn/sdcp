"""Prepare the two checked camera streams and their public practice receipts for download."""

import argparse
import errno
import gzip
import io
import json
import shutil
import tarfile
from hashlib import file_digest, sha256
from pathlib import Path

from audit import read, save


def digest(path):
    with path.open("rb") as source:
        return file_digest(source, "sha256").hexdigest()


def add(archive, name, data):
    info = tarfile.TarInfo(name)
    info.mode = 0o644
    info.size = len(data)
    archive.addfile(info, io.BytesIO(data))


def pack(runs, records, release, replay=None, *, cases=("parent", "trial"), extra_assets=()):
    release.mkdir()
    with (
        (release / "practice-records.tar.gz").open("xb") as packed,
        gzip.GzipFile(fileobj=packed, mode="wb", filename="", mtime=0) as compressed,
        tarfile.open(fileobj=compressed, mode="w|", format=tarfile.GNU_FORMAT) as archive,
    ):
        for role in cases:
            folder, dest = runs / role, records / role
            audit = read(dest / "audit.json")
            receipt = read(folder / "practice.json")
            for name in ("practice.json", "gga_run_details.json", "submission.parquet", "camera.json"):
                shutil.copyfile(folder / name, dest / name)
            ledger = gzip.compress((folder / "turns.jsonl").read_bytes(), mtime=0)
            (dest / "turns.jsonl.gz").write_bytes(ledger)
            names = {
                "audit.json",
                "pairs.json",
                "camera.json",
                "practice.json",
                "gga_run_details.json",
                "submission.parquet",
                "turns.jsonl.gz",
                audit["peak_image"],
                audit["ending_image"],
            }
            names.update(f"{frame:05d}.jpg" for frame in audit["opening"]["frames"])
            for name in sorted(names):
                add(archive, f"{role}/{name}", (dest / name).read_bytes())
            for attempt in receipt["maze_attempts"]:
                for kind in ("opening", "peak", "depletion"):
                    picture = attempt.get(kind)
                    if picture is None:
                        continue
                    name = picture["image"]
                    if Path(name).name != name:
                        raise ValueError("Unexpected attempt picture name")
                    data = (folder / name).read_bytes()
                    if sha256(data).hexdigest() != picture["sha256"]:
                        raise ValueError(f"{role} {name} differs from the practice receipt")
                    add(archive, f"{role}/{name}", data)
            stream = folder / "decisions.zst"
            if stream.stat().st_size != audit["storage"]["stream_bytes"]:
                raise ValueError("Stream size differs from the replay")
            output = release / (role + "-decisions.zst")
            try:
                output.hardlink_to(stream)
            except OSError as error:
                if error.errno not in (errno.EXDEV, errno.ENOTSUP, errno.EPERM):
                    raise
                shutil.copyfile(stream, output)
    if replay is not None:
        shutil.copyfile(replay, release / "ten-minutes.mp4")
    for path in extra_assets:
        target = release / path.name
        if target.exists():
            raise FileExistsError(target)
        shutil.copyfile(path, target)
    manifest = {
        path.name: {"bytes": path.stat().st_size, "sha256": digest(path)}
        for path in sorted(release.iterdir())
    }
    save(release / "archives.json", manifest)
    return manifest


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    for name in ("runs", "records", "release"):
        p.add_argument(name, type=lambda value: Path(value).resolve())
    p.add_argument("--replay", type=Path, help="Include the encoded side-by-side replay in the release.")
    args = p.parse_args()
    print(json.dumps(pack(args.runs, args.records, args.release, args.replay), indent=2))
