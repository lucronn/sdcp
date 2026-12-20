"""Derive a guest RAM trial from the previous buffered, default-thread Cavebots worker."""

import argparse
import os
from pathlib import Path
import shutil


def prepare(source, dest, memory_mib):
    original = (source / "launch.sh").read_text()
    flag = "-smp 4 -m 1536 "
    if memory_mib not in (1536, 2560) or original.count(flag) != 1:
        raise ValueError("Unexpected worker CPU or memory configuration")
    dest.mkdir()
    shutil.copytree(source / "input", dest / "input")
    source_gid = (source / "input").stat().st_gid
    if (dest / "input").stat().st_gid != source_gid:
        os.chown(dest / "input", -1, source_gid)
    schedule = dest / "input/schedule.tsv"
    schedule.unlink()
    schedule.write_text("memory-long 10 memory default\n")
    (dest / "output").mkdir()
    (dest / "runtime.sqfs").symlink_to((source / "runtime.sqfs").resolve(strict=True))
    (dest / "launch.sh").write_text(original.replace(flag, f"-smp 4 -m {memory_mib} "))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("dest", type=Path)
    parser.add_argument("memory_mib", type=int, choices=(1536, 2560))
    args = parser.parse_args()
    prepare(args.source, args.dest, args.memory_mib)
