"""Archive every original scored game and check all decompressed members against the captures."""

import argparse
import json
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from compare import ROLES

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "animated-number-merge/linux-release"))
from archive_replay import checksum, encode, recording_order, verify_compressed

RECORDS = (
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
    "turns.jsonl",
    "pictures.json",
)


def pack(root, out, *, folders=None):
    files = {}
    order = []
    counts = {}
    if folders is None:
        folders = [case + "-" + role for case, roles in ROLES.items() for role in roles]
        if (root / "repeat-B/pictures.json").is_file():
            folders.append("repeat-B")
    for name in folders:
        folder = root / name
        source = {
            str(path.relative_to(folder)): (path.stat().st_size, checksum(path))
            for path in [
                *(folder / file for file in RECORDS),
                *(folder / "pictures").glob("*.jpg"),
            ]
        }
        names, images, samples = recording_order(folder, source)
        counts[name] = {
            "distinct_jpegs": images,
            "references_including_decision": samples,
        }
        order.extend(name + "/" + key for key in names)
        files.update({name + "/" + key: v for key, v in source.items()})
    out.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=out.parent) as work:
        archive = Path(work) / "flights.tar.zst"
        encode(root, files, order, archive)
        verify_compressed(archive, files)
        archive.replace(out)
    return {
        "name": out.name,
        "bytes": out.stat().st_size,
        "sha256": checksum(out),
        "files": len(files),
        "games": counts,
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("out", type=Path)
    a = cli.parse_args()
    v = pack(a.games, a.out)
    (HERE / "archive.json").write_text(json.dumps(v, indent=2) + "\n")
    print(v["bytes"], v["sha256"])
