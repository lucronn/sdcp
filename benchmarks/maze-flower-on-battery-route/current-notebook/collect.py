"""Package completed first attempts with their real launch records."""

import argparse
from hashlib import sha256
import json
from pathlib import Path
from runpy import run_path


def collect(games, output, packer, tags):
    pack = run_path(str(packer))["pack"]
    output.mkdir(parents=True, exist_ok=True)
    for tag in tags:
        receipt = (games / (tag + ".job.json")).read_bytes()
        job = json.loads(receipt)
        assert job["slot"] == tag and job["end_ns"] > job["start_ns"]
        tmp = output / (tag + ".partial")
        archive = output / (tag + ".tar.xz")
        assert not archive.exists()
        run = games / tag
        practice = json.loads((run / "practice.json").read_bytes())
        extra_files = []
        for episode in practice.get("episodes", [practice]):
            if episode["game"] != "blarglike" or episode["displayed_peak"] is not None:
                continue
            folder = run / episode["evidence_directory"]
            seen = set()
            for photo in sorted((folder / "opening").glob("*.jpg")):
                digest = sha256(photo.read_bytes()).digest()
                if digest not in seen:
                    extra_files.append(str(photo.relative_to(run)))
                    seen.add(digest)
        try:
            pack(run, tmp, timings=tag == "profiled", extra_files=extra_files)
            tmp.rename(archive)
        finally:
            tmp.unlink(missing_ok=True)
        (output / (tag + ".job.json")).write_bytes(receipt)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("games", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("packer", type=Path)
    parser.add_argument("tags", nargs="+")
    args = parser.parse_args()
    collect(args.games, args.output, args.packer, args.tags)
