"""Keep the camera, controls and organizer receipts used for the independent round count."""

import argparse
from pathlib import Path
import tarfile


def archive(games, case, target):
    folder = games / case
    files = [folder / "schedule.json"]
    for role in ("release", "trial"):
        game = folder / role
        files.extend(
            game / name
            for name in (
                "turns.jsonl",
                "pictures.json",
                "practice.json",
                "gga_run_details.json",
                "submission.parquet",
                "notebook/listening.json",
            )
        )
        files.extend(sorted((game / "pictures").glob("*.jpg")))
    with tarfile.open(target, "x:xz") as output:
        for path in files:
            meta = tarfile.TarInfo(path.relative_to(games).as_posix())
            meta.size = path.stat().st_size
            with path.open("rb") as inp:
                output.addfile(meta, inp)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("games", type=Path)
    cli.add_argument("case")
    cli.add_argument("target", type=Path)
    args = cli.parse_args()
    archive(args.games, args.case, args.target)
