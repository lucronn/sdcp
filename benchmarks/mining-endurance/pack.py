"""Archive the original organizer records and every JPEG delivered in a full mining game."""

import argparse
import json
import os
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "animated-number-merge/linux-release"))
from archive_replay import checksum, encode, recording_order, verify_compressed

RECORDS = (
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
    "pictures.json",
    "turns.jsonl",
)


def pack(folder, dest):
    files = {}
    for path in [
        *(folder / name for name in RECORDS),
        *(folder / "pictures").glob("*.jpg"),
    ]:
        files[str(path.relative_to(folder))] = (path.stat().st_size, checksum(path))
    names, images, samples = recording_order(folder, files)
    assert images == len(files) - len(RECORDS)
    dest.mkdir(parents=True, exist_ok=True)
    output = dest / (folder.name + ".tar.zst")
    with TemporaryDirectory(dir=dest) as work:
        temp = Path(work) / output.name
        encode(folder, files, names, temp)
        verify_compressed(temp, files)
        os.replace(temp, output)
    return {
        "name": output.name,
        "bytes": output.stat().st_size,
        "sha256": checksum(output),
        "distinct_jpegs": images,
        "image_references_including_decision": samples,
        "regular_files": len(files),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("game", type=Path)
    cli.add_argument("destination", type=Path)
    args = cli.parse_args()
    receipt = pack(args.game.resolve(), args.destination.resolve())
    (args.destination / (args.game.name + ".json")).write_text(
        json.dumps(receipt, indent=2) + "\n"
    )
    print(receipt, flush=True)
