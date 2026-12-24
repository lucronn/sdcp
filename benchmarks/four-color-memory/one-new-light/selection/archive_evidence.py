"""Package the verified Linux runs and returned Kaggle practice circuit for public reproduction."""

import argparse
import json
import tarfile
from hashlib import file_digest, sha256
from pathlib import Path

ROOTS = ("linux-games", "linux-setup", "linux-stock", "kaggle/returned-records")
FILES = ("kaggle/hosted.json", "kaggle/comparison.json", "kaggle/submission.parquet")


def pack(records, target):
    files = [records / name for name in FILES]
    for directory in ROOTS:
        root = records / directory
        if not root.is_dir():
            raise FileNotFoundError(root)
        files.extend(p for p in root.rglob("*") if p.is_file())
    for run in sorted((records / "receipt-repeats").iterdir()):
        files.extend(
            run / name
            for name in (
                "pictures.json",
                "turns.jsonl",
                "practice.json",
                "gga_run_details.json",
                "submission.parquet",
            )
        )
        files.extend((run / "pictures").glob("*.jpg"))
        files.extend(run.glob("*.jpg"))
    stored = {}
    with tarfile.open(target, "w:xz", format=tarfile.GNU_FORMAT, preset=3) as archive:
        for path in sorted(files):
            info = tarfile.TarInfo(path.relative_to(records).as_posix())
            with path.open("rb") as data:
                digest = file_digest(data, "sha256").digest()
                if digest in stored:
                    info.type = tarfile.LNKTYPE
                    info.linkname = stored[digest]
                    archive.addfile(info)
                else:
                    data.seek(0)
                    info.size = path.stat().st_size
                    archive.addfile(info, data)
                    stored[digest] = info.name
    return {
        "asset": target.name,
        "sha256": sha256(target.read_bytes()).hexdigest(),
        "bytes": target.stat().st_size,
        "files": len(files),
        "distinct_contents": len(stored),
    }


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("evidence", type=Path)
    cli.add_argument("archive", type=Path)
    args = cli.parse_args()
    print(json.dumps(pack(args.evidence, args.archive), indent=2))
