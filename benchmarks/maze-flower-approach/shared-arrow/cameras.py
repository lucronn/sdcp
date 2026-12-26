"""Pack or restore the exact decision JPEGs indexed by the published ledgers."""

import gzip
import json
import subprocess
import tarfile
from argparse import ArgumentParser
from hashlib import sha256
from io import BytesIO
from pathlib import Path

from measure import picture
from play import HERE


def index():
    frames = {}
    for ledger in sorted((HERE / "records").glob("*/turns.jsonl.gz")):
        for line in gzip.decompress(ledger.read_bytes()).splitlines():
            row = json.loads(line)
            frames.setdefault(row["image_sha256"], []).append((ledger.parent.name, row["frame"]))
    if len(list((HERE / "records").glob("*/turns.jsonl.gz"))) != 6:
        raise ValueError("Expected all six game ledgers")
    return frames


def pack(bundle, runs, frames):
    with (
        bundle.open("xb") as output,
        subprocess.Popen(
            ["zstd", "-q", "-3", "-T1", "--long=26", "-c"], stdin=subprocess.PIPE, stdout=output
        ) as encoder,
    ):
        with tarfile.open(mode="w|", fileobj=encoder.stdin) as archive:
            for digest, uses in frames.items():
                run, frame = uses[0]
                data = picture(runs / run, frame).read_bytes()
                if sha256(data).hexdigest() != digest:
                    raise ValueError(f"Camera differs at {run} frame {frame}")
                for other_run, other_frame in uses[1:]:
                    if picture(runs / other_run, other_frame).read_bytes() != data:
                        raise ValueError(f"Repeated camera differs at {other_run} frame {other_frame}")
                entry = tarfile.TarInfo(digest + ".jpg")
                entry.size = len(data)
                archive.addfile(entry, BytesIO(data))
        encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Camera compression failed")


def restore(bundle, runs, frames):
    runs.mkdir()
    for ledger in (HERE / "records").glob("*/turns.jsonl.gz"):
        folder = runs / ledger.parent.name
        (folder / "opening").mkdir(parents=True)
        (folder / "later").mkdir()
        (folder / "turns.jsonl").write_bytes(gzip.decompress(ledger.read_bytes()))
        (folder / "practice.json").write_bytes((ledger.parent / "practice.json").read_bytes())
    seen = set()
    with subprocess.Popen(["zstd", "-q", "-dc", str(bundle)], stdout=subprocess.PIPE) as decoder:
        with tarfile.open(mode="r|", fileobj=decoder.stdout) as archive:
            for entry in archive:
                digest = entry.name.removesuffix(".jpg")
                if (
                    not entry.isfile()
                    or entry.name != digest + ".jpg"
                    or digest not in frames
                    or digest in seen
                    or not 0 < entry.size <= 8 * 1024 * 1024
                ):
                    raise ValueError("Unexpected camera archive member")
                data = archive.extractfile(entry).read()
                if sha256(data).hexdigest() != digest:
                    raise ValueError("Camera content differs from its ledger")
                seen.add(digest)
                paths = [picture(runs / run, frame) for run, frame in frames[digest]]
                paths[0].write_bytes(data)
                for path in paths[1:]:
                    path.hardlink_to(paths[0])
        # Consume the tar terminator and padding before checking the decoder.
        while decoder.stdout.read(64 * 1024):
            pass
        if decoder.wait() or seen != set(frames):
            raise ValueError("Incomplete camera bundle")


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("pack", "restore"))
    parser.add_argument("bundle", type=Path)
    parser.add_argument("runs", type=Path)
    args = parser.parse_args()
    frames = index()
    (pack if args.action == "pack" else restore)(args.bundle, args.runs, frames)
    print(f"{len(frames)} distinct JPEGs for {sum(map(len, frames.values()))} decisions")
