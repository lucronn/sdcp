"""Collect the completed ordinary and linked practice runs on one host."""

import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import stat
import tarfile


def add_bytes(archive, name, content):
    entry = tarfile.TarInfo(name)
    entry.size = len(content)
    archive.addfile(entry, BytesIO(content))


def pack(root, host, destination):
    stored = set()
    with tarfile.open(destination, "x:xz", preset=3) as archive:
        for mode in ("ordinary", "linked"):
            run = root / f"{host}-{mode}"
            for name in ("practice.json", "gga_run_details.json", "submission.parquet"):
                add_bytes(archive, f"{mode}/{name}", (run / name).read_bytes())
            for game in ("blarglike", "off_line"):
                base = run / "games" / game
                prefix = f"{mode}/{game}"
                for name in ("practice.json", "turns.jsonl"):
                    add_bytes(archive, f"{prefix}/{name}", (base / name).read_bytes())
                frames = {}
                for picture in sorted((base / "opening").glob("*.jpg")):
                    info = picture.lstat()
                    if not stat.S_ISREG(info.st_mode):
                        raise ValueError(picture)
                    content = picture.read_bytes()
                    digest = hashlib.sha256(content).hexdigest()
                    if digest not in stored:
                        add_bytes(archive, f"pictures/{digest}.jpg", content)
                        stored.add(digest)
                    frames[picture.name] = dict(sha256=digest, bytes=len(content),
                                                device=info.st_dev, inode=info.st_ino,
                                                blocks_512=info.st_blocks)
                add_bytes(archive, f"{prefix}/opening-files.json", json.dumps(frames, indent=2).encode())


def pack_final(main_archive, full_recording, destination):
    with tarfile.open(main_archive) as main:
        known = {m.name: main.extractfile(m).read() for m in main if m.name.startswith("pictures/")}
    with tarfile.open(full_recording) as original, tarfile.open(destination, "x:xz", preset=3) as compact:
        for name in ("practice.json", "gga_run_details.json", "submission.parquet", "turns.jsonl"):
            add_bytes(compact, name, original.extractfile(name).read())
        frames = {}
        for member in original:
            if not member.name.startswith("opening/"):
                continue
            jpeg = original.extractfile(member).read()
            digest = hashlib.sha256(jpeg).hexdigest()
            name = f"pictures/{digest}.jpg"
            if name in known:
                assert known[name] == jpeg
            else:
                add_bytes(compact, name, jpeg)
                known[name] = jpeg
            frames[member.name] = digest
        add_bytes(compact, "opening-files.json", json.dumps(frames, indent=2).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("host", choices=("mac", "linux"))
    parser.add_argument("destination", type=Path)
    parser.add_argument("--final-recording", type=Path, help="Original tar of the installed runner's six-second maze")
    args = parser.parse_args()
    if args.final_recording is None:
        pack(args.root, args.host, args.destination)
    else:
        pack_final(args.root / f"{args.host}.tar.xz", args.final_recording, args.destination)
