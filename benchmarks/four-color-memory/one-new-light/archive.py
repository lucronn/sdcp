"""Package only original camera frames, decisions and organizer receipts for each comparison."""

import json
import tarfile
from argparse import ArgumentParser
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
FIELDS = (
    "pictures.json",
    "turns.jsonl",
    "practice.json",
    "gga_run_details.json",
    "submission.parquet",
)
GROUPS = {
    "development": ("development-release", "development-final"),
    "fresh": ("fresh-release", "fresh-trial"),
    "transfer": ("transfer-release", "transfer-trial"),
    "wheel": ("selected-wheel", "original-wheel"),
}


def archive_group(root, target, folders):
    with tarfile.open(target, "w:xz", format=tarfile.GNU_FORMAT, preset=3) as tar:
        for folder in folders:
            path = root / folder
            for item in sorted(
                [path / f for f in FIELDS] + list((path / "pictures").glob("*.jpg"))
            ):
                info = tarfile.TarInfo(
                    (Path(folder) / item.relative_to(path)).as_posix()
                )
                info.size = item.stat().st_size
                with item.open("rb") as content:
                    tar.addfile(info, content)


def archive(root, output):
    output.mkdir(exist_ok=True)
    assets = {}
    for name, folders in GROUPS.items():
        target = output / (name + ".tar.xz")
        archive_group(root, target, folders)
        assets[target.name] = {
            "bytes": target.stat().st_size,
            "sha256": sha256(target.read_bytes()).hexdigest(),
        }
    return assets


if __name__ == "__main__":
    cli = ArgumentParser(description=__doc__)
    cli.add_argument("records", type=Path)
    cli.add_argument("output", type=Path)
    args = cli.parse_args()
    archived = archive(args.records, args.output)
    (HERE / "archives.json").write_text(json.dumps(archived, indent=2) + "\n")
