"""A lossless stream of decision JPEGs, indexed by the practice ledger."""

import json
import subprocess
from contextlib import closing, contextmanager
from hashlib import sha256


@contextmanager
def writer(path):
    with (
        path.open("xb") as output,
        subprocess.Popen(
            ["zstd", "-q", "-1", "-T1", "--long=26", "-c"], stdin=subprocess.PIPE, stdout=output
        ) as encoder,
    ):
        try:
            yield encoder.stdin
        finally:
            encoder.stdin.close()
        if encoder.wait():
            raise RuntimeError("Could not finish the JPEG stream")


def frames(stream_path, rows):
    previous = -1
    with subprocess.Popen(
        ["zstd", "-qdc", str(stream_path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as decoder:
        with decoder.stdout as source:
            for row in rows:
                size, frame = row["image_bytes"], row["frame"]
                if (
                    type(size) is not int
                    or not 0 < size <= 8 * 1024 * 1024
                    or type(frame) is not int
                    or frame <= previous
                ):
                    raise ValueError("Invalid camera ledger order or length")
                raw = source.read(size)
                if (
                    len(raw) != size
                    or not raw.startswith(b"\xff\xd8")
                    or sha256(raw).hexdigest() != row["image_sha256"]
                ):
                    raise ValueError(f"Decision JPEG differs at frame {frame}")
                previous = frame
                yield row, raw
            if previous == -1 or source.read(1):
                raise ValueError("Empty ledger or extra camera data")
        if decoder.wait():
            raise ValueError("Incomplete compressed camera stream")


def verify(stream_path, ledger):
    count = total = 0
    with ledger.open() as log:
        for _, raw in frames(stream_path, map(json.loads, log)):
            count += 1
            total += len(raw)
    return {"decisions": count, "jpeg_bytes": total, "stream_bytes": stream_path.stat().st_size}


if __name__ == "__main__":
    import argparse
    import gzip
    from pathlib import Path

    parser = argparse.ArgumentParser(
        description="Extract one checked decision picture at its original resolution."
    )
    parser.add_argument("folder", type=Path)
    parser.add_argument("frame", type=int)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    plain = args.folder / "turns.jsonl"
    with (
        plain.open() if plain.exists() else gzip.open(args.folder / "turns.jsonl.gz", "rt")
    ) as log, closing(frames(args.folder / "decisions.zst", map(json.loads, log))) as pictures:
        for row, raw in pictures:
            if row["frame"] == args.frame:
                with args.output.open("xb") as output:
                    output.write(raw)
                print(args.output, row["image_sha256"])
                break
        else:
            parser.error("That frame was not a delivered decision")
