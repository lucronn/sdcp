"""Rebuild both frozen notebooks and rescore the published organizer recordings."""

import argparse
import json
from pathlib import Path
import subprocess
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "last-clear-turn"))
from study import build
from race_archives import unpack_archive


def verify(archives, work):
    work.mkdir(parents=True)
    players = work / "players"
    build(players, HERE)
    evidence = work / "evidence"
    evidence.mkdir()
    for road, item in json.loads((HERE / "archives.json").read_bytes()).items():
        unpack_archive(item, archives / item["asset"], evidence / road)
    subprocess.run(
        [
            sys.executable,
            HERE / "measure.py",
            evidence,
            "--players",
            players,
            "--kit",
            players / "kit",
        ],
        check=True,
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("archives", type=Path)
    parser.add_argument("new_work_directory", type=Path)
    args = parser.parse_args()
    verify(args.archives.resolve(), args.new_work_directory.resolve())
