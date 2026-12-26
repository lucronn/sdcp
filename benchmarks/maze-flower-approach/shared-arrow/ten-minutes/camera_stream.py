"""A lossless stream of decision JPEGs, indexed by the practice ledger."""

import json
import subprocess
from contextlib import closing, contextmanager
from hashlib import sha256
from camera_seek import MAX_JPEG, read_range, read_table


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


def extent(row, previous):
    size, frame = row["image_bytes"], row["frame"]
    if type(size) is not int or not 0 < size <= MAX_JPEG or type(frame) is not int or frame <= previous:
        raise ValueError("Invalid camera ledger order or length")
    return size, frame


def check_picture(raw, row):
    if (len(raw) != row["image_bytes"] or not raw.startswith(b"\xff\xd8")
            or sha256(raw).hexdigest() != row["image_sha256"]):
        raise ValueError(f"Decision JPEG differs at frame {row['frame']}")


def frames(stream_path, rows):
    with stream_path.open("rb") as stream:
        read_table(stream)
    previous = -1
    with subprocess.Popen(
        ["zstd", "-qdc", str(stream_path)], stdout=subprocess.PIPE, stderr=subprocess.DEVNULL
    ) as decoder:
        with decoder.stdout as source:
            for row in rows:
                size, frame = extent(row, previous)
                raw = source.read(size)
                check_picture(raw, row)
                previous = frame
                yield row, raw
            if previous == -1 or source.read(1):
                raise ValueError("Empty ledger or extra camera data")
        if decoder.wait():
            raise ValueError("Incomplete compressed camera stream")


def frame_at(stream_path, rows, wanted):
    with stream_path.open("rb") as source:
        table = read_table(source)
        if table is not None:
            offset, previous, selected = 0, -1, None
            for row in rows:
                size, previous = extent(row, previous)
                if previous == wanted:
                    selected = offset, row
                offset += size
            if offset != sum(raw for _, raw in table):
                raise ValueError("Camera ledger length differs from index")
            if selected is not None:
                start, row = selected
                raw = read_range(source, table, start, row["image_bytes"])
                check_picture(raw, row)
                return row, raw
        else:
            with closing(frames(stream_path, rows)) as pictures:
                for row, raw in pictures:
                    if row["frame"] == wanted:
                        return row, raw
    raise ValueError("That frame was not a delivered decision")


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
    try:
        with (plain.open() if plain.exists() else gzip.open(args.folder / "turns.jsonl.gz", "rt")) as log:
            row, raw = frame_at(args.folder / "decisions.zst", map(json.loads, log), args.frame)
    except ValueError as error:
        parser.error(str(error))
    with args.output.open("xb") as output:
        output.write(raw)
    print(args.output, row["image_sha256"])
