"""Store nested clocks beside the same organizer turns and pack lossless public replay inputs."""

import argparse
import gzip
import json
import tarfile
from hashlib import sha256
from pathlib import Path


def rows(path):
    return [json.loads(line) for line in path.read_bytes().splitlines()]


def pack(run, target):
    record = {
        "practice": json.loads((run / "practice.json").read_bytes()),
        "turns": rows(run / "turns.jsonl"),
        "outer": rows(run / "decision-timings.jsonl"),
        "captured": rows(run / "capture/turns.jsonl"),
    }
    target.write_bytes(
        gzip.compress(json.dumps(record, separators=(",", ":")).encode(), mtime=0)
    )


def archive(runs, destination):
    saved = {}
    with tarfile.open(destination, "x:gz", compresslevel=3) as out:
        for run in runs:
            out.add(
                run / "capture/turns.jsonl", arcname=run.name + "/capture/turns.jsonl"
            )
            for file in sorted((run / "capture/images").glob("*.jpg")):
                assert sha256(file.read_bytes()).hexdigest() == file.stem
                name = f"{run.name}/capture/images/{file.name}"
                if file.name in saved:
                    link = tarfile.TarInfo(name)
                    link.type = tarfile.LNKTYPE
                    link.linkname = saved[file.name]
                    out.addfile(link)
                else:
                    out.add(file, arcname=name)
                    saved[file.name] = name


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("pilot_linux", type=Path)
    args = parser.parse_args()
    hosts = [args.root / host for host in ("mac", "linux")]
    for run in hosts:
        pack(run, args.output / (run.name + "-game.json.gz"))
    archive([*hosts, args.pilot_linux], args.asset)
