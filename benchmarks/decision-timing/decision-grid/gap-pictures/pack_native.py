"""Retain the original receipts and all gap JPEGs from completed practice invocations."""
import argparse
import json
from pathlib import Path
import tarfile


def files(work, host):
    yield work / "installation.json", "installation.json"
    yield work / "suite.log", "suite.log"
    yield work / f"{host}-installed-replay.json", "installed-replay.json"
    if host == "linux":
        yield work / "native-cave.log", "native-cave.log"
    modes = ("opt", "default", "cave", "delay") if host == "linux" else ("opt", "default")
    for mode in modes:
        root = work / f"{host}-native-{mode}"
        for name in ("practice.json", "gga_run_details.json", "submission.parquet",
                     "notebook/listening.json"):
            yield root / name, f"{mode}/{name}"
        if (root / "games").is_dir():
            for game in sorted((root / "games").iterdir()):
                for name in ("practice.json", "turns.jsonl"):
                    yield game / name, f"{mode}/games/{game.name}/{name}"
        else:
            yield root / "turns.jsonl", f"{mode}/turns.jsonl"
        summary, images = root / "gap-pictures.json", root / "gap-pictures"
        if mode == "default" and (summary.exists() or images.exists()):
            raise ValueError("Default invocation generated gap evidence")
        if mode != "default":
            yield summary, f"{mode}/{summary.name}"
        for image in sorted(images.glob("*")):
            if image.suffix != ".jpg":
                raise ValueError(image)
            yield image, f"{mode}/gap-pictures/{image.name}"
        if mode == "delay":
            turns = [json.loads(line) for line in (root / "turns.jsonl").read_bytes().splitlines()]
            frames = {pair[field] for row in turns if (pair := row.get("gap_pictures"))
                      for field in ("issued_frame", "next_frame")}
            for frame in sorted(frames):
                name = f"opening/{frame:05}.jpg"
                yield root / name, f"{mode}/{name}"


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("archive", type=Path)
    args = parser.parse_args()
    with tarfile.open(args.archive, "w:xz") as tape:
        for path, name in files(args.work, args.host):
            info = tarfile.TarInfo(name)
            info.size = path.stat().st_size
            with path.open("rb") as stream:
                tape.addfile(info, stream)
