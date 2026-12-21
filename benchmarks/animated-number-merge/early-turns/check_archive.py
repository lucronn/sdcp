"""Verify a complete original game archive against its public receipts."""

import argparse
import json
import sys
import tarfile
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
from pack_game import RECORDS, checksum


def inspect(study, archive):
    record = json.loads((study / "gateway.json").read_bytes())
    assert (
        archive.stat().st_size == record["archive_bytes"]
        and checksum(archive) == record["archive_sha256"]
    )
    seen = set()
    required = set()
    with tarfile.open(archive, "r|gz") as stream:
        for item in stream:
            assert item.isfile() and item.name not in seen
            seen.add(item.name)
            raw = stream.extractfile(item).read()
            if item.name in (
                "practice.json",
                "submission.parquet",
                "gga_run_details.json",
            ):
                assert raw == (study / item.name).read_bytes()
            elif item.name == "pictures.json":
                pictures = json.loads(raw)
                for turn in pictures:
                    required.add(turn["image"])
                    required.update(key for _, key in turn["recent"])
            elif item.name == "turns.jsonl":
                turns = list(map(json.loads, raw.splitlines()))
            else:
                assert item.name == "pictures/" + sha256(raw).hexdigest() + ".jpg"
    assert seen == set(RECORDS) | {"pictures/" + key + ".jpg" for key in required}
    assert (
        len(required) == record["included_jpegs"] == record["distinct_jpegs"]
        and not record["reused_jpegs"]
    )
    assert [(r["frame"], r["image_sha256"]) for r in turns] == [
        (p["frame"], p["image"]) for p in pictures
    ]
    assert len(turns) == record["steps"]
    return {
        "archive": archive.name,
        "bytes": record["archive_bytes"],
        "sha256": record["archive_sha256"],
        "checked_pictures": len(required),
        "turns": len(turns),
    }


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("study", type=Path)
    p.add_argument("archive", type=Path)
    print(json.dumps(inspect(**vars(p.parse_args())), indent=2))
