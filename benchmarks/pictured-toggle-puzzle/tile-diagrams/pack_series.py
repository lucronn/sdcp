"""Retain the original game crops and input ledger without the temporary browser profile."""

import json
from pathlib import Path
import shutil
import sys
import tarfile
from tempfile import TemporaryDirectory


def pack(root, name, output):
    case = root / "external" / name
    job = json.loads((case / "job.json").read_bytes())
    output.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output) as scratch:
        folder = Path(scratch) / name
        folder.mkdir()
        for file in (
            "launch-url.txt",
            "job.json",
            "viewport.json",
            "opening-crop.json",
            "opening-crop.png",
        ):
            if job["exit"] == 0 or (case / file).exists():
                shutil.copyfile(case / file, folder / file)
        if (case / "take1").is_dir():
            with tarfile.open(folder / "take1.tar.gz", "w:gz") as tape:
                tape.add(case / "take1", arcname="take1")
        if job["exit"] and (case / "controller.log").exists():
            shutil.copyfile(case / "controller.log", folder / "controller.log")
        for file in ("status-before.png", "status-after.png"):
            if job["exit"] == 0 or (case / "take1" / file).exists():
                shutil.copyfile(case / "take1" / file, folder / file)
        folder.rename(output / name)


if __name__ == "__main__":
    pack(Path(sys.argv[1]), sys.argv[2], Path(sys.argv[3]))
